// Fair — auth context. Token persisted in SecureStore; session restored on
// launch. Scanning/comparison stay public — auth is only required to save
// (watchlist, price submission, account). Pattern salvaged from the May build
// (AuthContext + SecureStore + session restore), adapted to Expo Router.
import * as SecureStore from "expo-secure-store";
import {
  createContext, useCallback, useContext, useEffect, useMemo, useState,
  type ReactNode,
} from "react";
import {
  apiDeleteAccount, apiLogin, apiMe, apiRegister, Me, setAuthToken, setUnauthorizedHandler,
} from "./api";

import { Alert } from "react-native";
import { createSession, createSessionStorage } from "./session";

const TOKEN_KEY = "fair_token";
// All provider instances using this key share storage ordering and ownership.
const tokenStorage = createSessionStorage();

type AuthState = {
  user: Me | null;
  loading: boolean;
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (email: string, password: string, consentLocation: boolean) => Promise<void>;
  signOut: () => Promise<void>;
  deleteAccount: () => Promise<void>;
};

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<Me | null>(null);
  const [loading, setLoading] = useState(true);

  const session = useMemo(() => createSession<Me>({
    read: () => SecureStore.getItemAsync(TOKEN_KEY),
    write: (token) => SecureStore.setItemAsync(TOKEN_KEY, token),
    remove: () => SecureStore.deleteItemAsync(TOKEN_KEY),
    me: apiMe,
    publish: (token, me) => { setAuthToken(token); setUser(me); },
  }, tokenStorage), []);

  useEffect(() => {
    let mounted = true;
    const report = (error: unknown) => Alert.alert("Session cleanup", String(error));
    setUnauthorizedHandler(() => { void session.clear().catch(report); });
    void session.restore().catch(report).finally(() => {
      if (mounted) setLoading(false);
    });
    return () => {
      mounted = false;
      setUnauthorizedHandler(null);
      session.suspend();
    };
  }, [session]);

  const signIn = useCallback((email: string, password: string) =>
    session.adopt(() => apiLogin(email.trim().toLowerCase(), password)), [session]);

  const signUp = useCallback((email: string, password: string, consentLocation: boolean) =>
    session.adopt(() => apiRegister(email.trim().toLowerCase(), password, consentLocation)), [session]);

  const signOut = useCallback(() => session.clear(), [session]);

  // Apple App Review 5.1.1(v): in-app account deletion.
  const deleteAccount = useCallback(async () => {
    await apiDeleteAccount();
    await signOut();
  }, [signOut]);

  const value = useMemo(
    () => ({ user, loading, signIn, signUp, signOut, deleteAccount }),
    [user, loading, signIn, signUp, signOut, deleteAccount]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}
