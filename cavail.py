import paramiko
import os
import json
import sys
import requests

from socket import timeout as SocketTimeout
from concurrent.futures import ThreadPoolExecutor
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

date = datetime.now().strftime("%H-%M-%m")
index = f"cavail-{date}"

bannedStart = ["127","elastic","fias","rs"]
hosts = []
stats = []
maxThreads = 5
bulk = ""

timeoutSSH=8
port = os.getenv("RM_PORT")
username = os.getenv("RM_USER")
password = os.getenv("RM_PASSWD")

ELASTIC_URL=os.getenv("ELASTIC_URL")
ELASTIC_USR=os.getenv("ELASTIC_USR")
ELASTIC_PSW=os.getenv("ELASTIC_PSW")

def connectVM(ip, hostname):
    host = ip
    example = { "VM": hostname, "IP": ip, "STATUS" : "", "STATUS_IPR_default": ""}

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
            else:
                example["STATUS_IPR_default"] = "SOMETING WRONG"

    except SocketTimeout as error:
        example["STATUS"] = "TIMEOUT"
        example["STATUS_IPR_default"] = "NONE"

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

with ThreadPoolExecutor(max_workers=maxThreads) as executor:
    for host in hosts:
        executor.submit(connectVM, host[0], host[1])

for vmstat in stats:
    example_index = { "index": { "_index": index} }

    bulk += json.dumps(example_index) + "\n"
    bulk += json.dumps(vmstat) + "\n"

print(f"\nJSON BULK ARRAY:\n{bulk}")

url = f"{ELASTIC_URL}/{index}/_bulk"
headers = {"Content-Type": "application/x-ndjson"}
response = requests.post(
    url,
    headers=headers,
    auth=(ELASTIC_USR, ELASTIC_PSW),
    data=bulk,
    verify=False
)

if response.status_code == 200:
    print(f"\nSUCCESS: {response.status_code} - {response.text}")
else:
    print(f"\nERROR: {response.status_code} - {response.text}")

# #===================# MEMORY CHECK #===================#
# mem_end = get_memory_usage()
# print(f"Memory at end: {mem_end:.2f} MB")
# print(f"Memory consumed: {mem_end - mem_start:.2f} MB")
# #======================================================#
