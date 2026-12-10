import network_guard
import socket
import sys
checks = 0
for event, args in [('socket.getaddrinfo', ('invalid.test',80,0,0,0)),
                    ('socket.connect', (None,('127.0.0.1',1))),
                    ('socket.bind',(None,('127.0.0.1',0))),
                    ('socket.sendto',(None,('127.0.0.1',1))),
                    ('subprocess.Popen',('false',[],None,None))]:
    try: sys.audit(event,*args)
    except network_guard.NetworkProhibited: checks+=1
    else: raise AssertionError(event)
for family in [socket.AF_INET, socket.AF_INET6]:
    try: socket.socket(family,socket.SOCK_STREAM)
    except network_guard.NetworkProhibited: checks+=1
    else: raise AssertionError('IP socket created')
print(f'{checks} network denial checks passed; audit events/IP construction blocked before network I/O')
