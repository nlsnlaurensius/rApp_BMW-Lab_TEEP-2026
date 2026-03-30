set -x
echo "Undeploy the KPIMON-GO xApp"
sudo dms_cli uninstall --xapp_chart_name=kpimon-go --namespace=ricxapp

echo "Undeploy the RC xApp"
sudo dms_cli uninstall --xapp_chart_name=rc --namespace=ricxapp

echo "Undeploy the TS xApp"

sudo dms_cli uninstall --xapp_chart_name=hoxapp --namespace=ricxapp


sudo dms_cli uninstall --xapp_chart_name=hodxapp --namespace=ricxapp

