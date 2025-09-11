import paramiko
import os
import json
import sys
import requests

from datetime import datetime
from dotenv import load_dotenv

# #===================# MEMORY CHECK #===================#
# import psutil
# def get_memory_usage():
#     process = psutil.Process(os.getpid())
#     return process.memory_info().rss / 1024 / 1024

# mem_start = get_memory_usage()
# print(f"Memory at start: {mem_start:.2f} MB")
# #======================================================#

load_dotenv()

date = datetime.now().strftime("%H-%d-%m")
index = f"cavail-{date}"
example_index = { "index": { "_index": index } }

bannedStart = ["127","elastic","fias","rs"]
hosts = []
stats = []
bulk = ""

timeoutSSH=10
port = os.getenv("RM_PORT")
username = os.getenv("RM_USER")
password = os.getenv("RM_PASSWD")

ELASRIC_URL=os.getenv("ELASTIC_URL")
ELASTIC_USR=os.getenv("ELASTIC_USR")
ELASTIC_PSW=os.getenv("ELASTIC_PSW")

def connectVM(ip, hostname):
    host = ip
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

    print(example)
    stats.append(example)

with open("/etc/hosts","r", encoding="utf-8") as fileHosts:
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

for vmstat in stats:
    bulk += json.dumps(example_index) + "\n"
    bulk += json.dumps(vmstat) + "\n"

print(bulk)

# #===================# MEMORY CHECK #===================#
# mem_end = get_memory_usage()
# print(f"Memory at end: {mem_end:.2f} MB")
# print(f"Memory consumed: {mem_end - mem_start:.2f} MB")
# #======================================================#
