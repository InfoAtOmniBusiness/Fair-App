// One coordinator per credential key, shared across provider lifetimes.
export function createSessionStorage() {
  let queue: Promise<unknown> = Promise.resolve();
  let owner: symbol | null = null;
  return {
    claim: (next: symbol) => { owner = next; },
    owns: (candidate: symbol) => owner === candidate,
    enqueue: (work: () => Promise<void>) => {
      const result = queue.then(work);
      queue = result.catch(() => {});
      return result;
    },
  };
}
const defaultStorage = createSessionStorage();
const cleanupError = () => new Error('Session cleared in memory, but saved credentials could not be removed. Retry sign out before closing the app.');

export function createSession<T>(deps: {
  read: () => Promise<string | null>;
  write: (token: string) => Promise<void>;
  remove: () => Promise<void>;
  me: (token: string) => Promise<T>;
  publish: (token: string | null, user: T | null) => void;
}, storage = defaultStorage) {
  let operation = Symbol();
  const current = (mine: symbol) => operation === mine && storage.owns(mine);
  const begin = () => {
    operation = Symbol();
    storage.claim(operation);
    deps.publish(null, null);
    return operation;
  };
  const remove = async () => {
    try { await deps.remove(); } catch { throw cleanupError(); }
  };
  const adopt = async (getToken: () => Promise<string | null>) => {
    const mine = begin();
    try {
      // Authentication never occupies the credential storage queue.
      const token = await getToken();
      if (!current(mine) || !token) return;
      const user = await deps.me(token);
      if (!current(mine)) return;
      await storage.enqueue(async () => {
        if (!current(mine)) return;
        try { await deps.write(token); }
        catch (error) { await remove(); throw error; }
        // Cleanup remains inside the same storage transaction. A newer
        // controller cannot write until this obsolete write is removed.
        if (!current(mine)) { await remove(); return; }
        deps.publish(token, user);
      });
    } catch (error) {
      if (!current(mine)) return;
      deps.publish(null, null);
      await storage.enqueue(async () => { if (current(mine)) await remove(); });
      throw error;
    }
  };
  const clear = () => {
    begin();
    // This deletion must survive an immediate restore/remount. Later reads
    // and writes are ordered after it by the shared storage queue.
    return storage.enqueue(remove);
  };
  const restore = () => adopt(async () => {
    let token: string | null = null;
    await storage.enqueue(async () => { token = await deps.read(); });
    return token;
  });
  return { adopt, restore, clear,
    suspend: () => {
      if (current(operation)) deps.publish(null, null);
      operation = Symbol();
    } };
}
