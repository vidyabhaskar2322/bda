$ErrorActionPreference = 'Stop'
$check = wsl -e bash -lc 'hdfs dfsadmin -report >/dev/null 2>&1; echo $?'
if ($check -eq '0') { Write-Host 'HDFS is already running.'; exit 0 }
$cmd = @'
set -e
export JAVA_HOME=/usr/lib/jvm/temurin-8-jdk-amd64
test -f "$HOME/hadoop-data/name/current/VERSION" || { echo "Refusing to format: existing NameNode metadata was not found." >&2; exit 3; }
nohup hdfs --daemon start namenode >/tmp/disaster-hdfs-nn-start.log 2>&1 </dev/null
sleep 2
nohup hdfs --daemon start datanode >/tmp/disaster-hdfs-dn-start.log 2>&1 </dev/null
for n in $(seq 1 30); do
  if hdfs dfsadmin -report 2>/dev/null | grep -q 'Live datanodes (1)'; then exit 0; fi
  sleep 2
done
hdfs dfsadmin -report
exit 1
'@
$encoded = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($cmd))
wsl -e bash -lc "echo $encoded | base64 -d | bash"
if ($LASTEXITCODE -ne 0) { throw "HDFS failed to start (exit $LASTEXITCODE). Check WSL Hadoop logs in /home/wasteadmin/hadoop-data/logs." }
Write-Host 'HDFS NameNode and DataNode are live.'
