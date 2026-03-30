set -x
echo "Deploy RC xApp"
sudo dms_cli install --xapp_chart_name=rc --version=1.0.0 --namespace=ricxapp
echo "Deploy KPIMON-GO xApp"
sudo dms_cli install --xapp_chart_name=kpimon-go --version=2.0.1 --namespace=ricxapp
echo "Deploy QP xApp"
sudo dms_cli install --xapp_chart_name=hoxapp --version=0.0.1 --namespace=ricxapp
sudo dms_cli install --xapp_chart_name=hodxapp --version=0.0.1 --namespace=ricxapp
export Service_HO=$(sudo kubectl get services -n ricxapp | grep "\-hoxapp\-" | cut -f1 -d ' ')
export HO_IP=$(sudo kubectl get svc ${Service_HO} -n ricxapp -o yaml | grep clusterIP | awk '{print $2}')

curl -X POST "http://$(sudo kubectl get svc -A|grep appmgr|grep 8080|awk '{print $4}'):8080/ric/v1/register" -H 'accept: application/json' -H 'Content-Type: application/json' -d '{
  "appName": "hoxapp",
  "appVersion": "0.0.1",
  "appInstanceName": "hoxapp",
  "httpEndpoint": "",
  "rmrEndpoint": "${HO_IP}:4560",
  "config": " {\n    \"name\": \"hoxapp\",\n    \"version\": \"0.0.1\",\n    \"containers\": [{\"image\":{\"name\":\"blue89427999/ho-xapp\",\"registry\":\"docker.io\",\"tag\":\"0.0.1\"},\"name\":\"hoxapp\"}],\n    \"messaging\": {\n        \"ports\": [{\"container\":\"hoxapp\",\"description\":\"rmr route port for trafficxapp xapp\",\"name\":\"rmr-route\",\"port\":4561},{\"container\":\"hoxapp\",\"description\":\"rmr receive data port for trafficxapp\",\"name\":\"rmr-data\",\"policies\":[20008],\"port\":4560,\"rxMessages\":[\"TS_QOE_PREDICTION\",\"A1_POLICY_REQ\",\"TS_ANOMALY_UPDATE\"],\"txMessages\":[\"TS_UE_LIST\",\"TS_ANOMALY_ACK\"]}]\n    },\n    \"rmr\": {\n        \"protPort\": \"tcp:4560\",\n        \"maxSize\": 2072,\n        \"numWorkers\": 1,\n        \"txMessages\": [\"TS_UE_LIST\",\"TS_ANOMALY_ACK\"],\n        \"rxMessages\": [\"TS_QOE_PREDICTION\",\"A1_POLICY_REQ\",\"TS_ANOMALY_UPDATE\"],\n        \"policies\": [20008]\n    },\n    \"controls\": {\n        \"ts_control_api\": \"grpc\",\n        \"ts_control_ep\": \"service-ricxapp-rc-grpc-server.ricxapp.svc.cluster.local:7777\"\n    }\n    \n}\n"}  "
}'
sudo kubectl get pods -n ricxapp

