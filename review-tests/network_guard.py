"""Install before application imports. No IP sockets, DNS, or child processes."""
import socket
import sys

class NetworkProhibited(RuntimeError):
    pass

def deny_network(event, args):
    if (event in {'socket.connect', 'socket.bind', 'socket.sendto',
                  'socket.getaddrinfo', 'socket.gethostbyname',
                  'socket.gethostbyaddr', 'socket.getnameinfo',
                  'subprocess.Popen', 'os.system', 'os.posix_spawn'}
            or (event == 'socket.__new__' and args[1] != socket.AF_UNIX)):
        raise NetworkProhibited('Synthetic checks prohibit network/process access: ' + event)

sys.addaudithook(deny_network)
