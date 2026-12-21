# 每周设备检查（UniFi 全部 site + Ring Alarm）

`./run.sh` 运行两项检查，结果写到 `out/unifi.json` 和 `out/ring.json`，每份里都有 `problems` 列表：

| 类型 | 含义 |
|---|---|
| `offline` | UniFi 设备不在线 / Ring 设备通信异常或摄像头离线 |
| `firmware_update` | UniFi 设备有待升级固件 |
| `low_battery` | 电量 ≤ `LOW_BATTERY_PERCENT`（默认 30%），或 Ring 报告电量 low/none |
| `tamper` | Ring 传感器被拆/防拆报警 |
| `power` | Ring 基站/键盘外接电源异常或正在用备用电池 |

## 凭据

- **UniFi**：unifi.ui.com 里生成的 Site Manager API Key。在云端环境里作为 Network secret 保存（host `api.ui.com`，header `X-API-Key`）；本地运行则设环境变量 `UNIFI_API_KEY`。
  `--protect` 会通过云端 connector 尝试读取 UniFi Protect 传感器的电量，Console 不支持时只记录错误、不影响其它结果。
- **Ring**：Ring 没有官方 API，这里用的是非官方的 `ring-client-api`。需要先在自己电脑上生成 refresh token：
  `npx -p ring-client-api ring-auth-cli`（输入账号、密码和两步验证码）。
  通过环境变量 `RING_REFRESH_TOKEN` 或文件 `.ring-token` 提供。Ring 会轮换 token，新 token 会写回 `.ring-token`。

## 云端网络

需要放行：`api.ui.com`、`oauth.ring.com`、`api.ring.com`、`app.ring.com`、`prd-api-us.prd.rings.solutions`，
以及 Ring Alarm 实时连接用的 WebSocket 主机（由 Ring 动态分配，首次运行时从报错里确认）。
