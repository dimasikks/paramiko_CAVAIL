import paramiko
import os
from dotenv import load_dotenv
import json

load_dotenv()

stats = []
hosts = []
bannedStart = ["127","172","elastic","fias","rs"]

timeoutSSH=10

def connectVM(ip, hostname):
    host = ip
    port = os.getenv("RM_PORT")
    username = os.getenv("RM_USER")
    password = os.getenv("RM_PASSWD")

    example = { "VM": hostname, "IP": ip, "STATUS" : "", "STATUS_IPR_default": "" }

    try:
        with paramiko.SSHClient() as connection:
            example["STATUS"] = "AVAILABLE"

            connection.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            connection.connect(hostname=host, username=username, password=password, port=port, timeout=timeoutSSH)

            command = "((ip r | grep default > /dev/null) && echo \"ACTIVE\" > connectVM_ipr ) || echo \"DISABLE\" > connectVM_ipr && cat connectVM_ipr && rm connectVM_ipr"
            stdin, stdout, stderr = connection.exec_command(command)
            out = str(stdout.read())
            if "ACTIVE" in out:
                example["STATUS_IPR_default"] = "ACTIVE"
            elif "DISABLE" in out:
                example["STATUS_IPR_default"] = "DISABLE"

    except Exception as error:
        example["STATUS"] = "ERROR"
        example["STATUS_IPR_default"] = "NONE"

    stats.append(example)
    
with open("./test.hosts","r", encoding="utf-8") as fileHosts:
    while True:
        hostAll = fileHosts.readline()
        if not hostAll:
            break
        try:
            int(hostAll[0])
            hostAllSplit = hostAll.split()

            TRIG = True
            for deny in bannedStart:
                if hostAllSplit[0].startswith(deny) or hostAllSplit[1].startswith(deny):
                    TRIG = False
                    break
            
            if TRIG:
                pair = (hostAllSplit[0], hostAllSplit[1])
                hosts.append(pair)

        except ValueError:
            continue

for host in hosts:
    connectVM(host[0], host[1])

print(stats)
