# 小小白 离线升级到 V4 Wi-Fi

仅用于已可登录的 ZERO 3W。把 xxb-wifi.tar.gz 复制到板上，在板上执行以下命令。无需联网，不改已有网络、校准或音频配置。

```sh
tar xzf xxb-wifi.tar.gz
sudo bash xxb-wifi/install.sh
```

记下终端打印的热点密码。再次查看用 sudo cat /etc/xiaoxiaobai-ap.key。已连 Wi-Fi 时不会开热点。失去连接约 40 秒后，Mac 加入 XiaoXiaoBai-Setup，保留无互联网连接，手动访问 http://192.168.4.1/ 。提交后让 Mac 回到同一局域网，访问 http://radxa-zero3.local:8000/ 。失败则重新加入热点。热点开启期间如原网络恢复，可重启板子让它优先重连。

查看日志用 sudo journalctl -b -u xxb-wifi-setup 。停用配网用 sudo systemctl disable --now xxb-wifi-setup 。停用会断开当前配网热点。仅在可信环境使用，及时修改默认系统密码。
