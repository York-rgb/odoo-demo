# 每周设备检查（浏览器方式）

在 Claude 桌面版里使用，需要浏览器已登录 unifi.ui.com 和 ring.com。
把下面整段作为每周定时任务的提示词（周一 9:00 美东时间）：

---

请用浏览器做每周设备检查，用中文汇报。

1. **UniFi**：打开 https://unifi.ui.com ，在左侧 Organization Fabrics 选 **All Sites**（包含 HL-Group 和独立 site）。
   - 记下左侧 Status 里的 Critical Alarms、Update Available、Offline 数量。
   - 列出所有有告警标志、离线、或时间线有红色/大段黄色（断线）的 site。
   - 对有告警的 site 点进去，看是哪台设备、什么告警。
   - 若 site 装了 Protect 且有无线传感器，查看传感器电量，列出 ≤30% 的。
2. **Ring**：打开 https://account.ring.com ，逐个 location 查看 Ring Alarm 的所有设备（门窗传感器、动作传感器、键盘、基站等）以及带电池的摄像头/门铃。
   - 列出电量 ≤30% 或显示低电量的设备，按电量从低到高，注明 location 和设备名。
   - 列出离线、防拆告警、基站停电（使用备用电池）的设备。
3. 汇报格式：先“需要处理”的清单（低电量 → 离线 → 告警 → 待升级固件），再每个 site/location 一行简要状态。
   只读不改：不要点升级、重启、Adopt 或修改任何设置。
