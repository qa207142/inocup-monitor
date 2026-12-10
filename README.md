# 汇川杯官网设备外借监控 · 保姆级设置教程

用 GitHub Actions 每天定时检查"汇川杯"官网有没有设备外借相关的新消息，一旦命中关键词，立刻通过 Server酱 或 pushplus 推送到你的微信。全程零代码基础可完成，零 pip 依赖。

---

## 一、准备工作

你只需要：
- 一部能扫码的微信
- 一台能上网的电脑或手机
- 全程不需要安装任何软件、不需要 pip install

---

## 二、注册 Server酱，拿到 SendKey

1. 浏览器打开官网：https://sct.ftqq.com/
2. 点击页面上的 **微信扫码登录**，用微信扫码完成注册（首次扫码即自动注册）。
3. 登录后，在首页找到 **SendKey**，它是一串以 `SCT` 开头的字符（例如 `SCT123456XXXXXXXXXXXXX`）。
4. 复制并妥善保存这串 SendKey，后面要填到 GitHub 里。
5. **重要**：扫码登录后，微信里会出现"方糖"公众号，**务必关注它**——Server酱的消息就是通过这个公众号推送给你的。找不到就在微信顶部搜索"方糖"关注。

---

## 三、注册 GitHub，新建一个仓库

1. 浏览器打开 https://github.com/ ，点击右上角 **Sign up** 注册账号（已有账号直接 Sign in）。
2. 登录后点击右上角 **+** 号 → **New repository**。
3. 填写：
   - Repository name：例如 `inocup-monitor`
   - 可见性选 **Public**（定时任务建议公开仓库，且避免私有仓库的 Actions 时长限制）
4. 点击 **Create repository**，仓库创建完成。

---

## 四、往仓库里添加两个文件（全程网页操作，不用装 Git）

### 第 1 个文件：monitor.py

1. 在仓库首页点击 **Add file → Create new file**。
2. 文件名输入框里输入：`monitor.py`
3. 把本项目 [monitor.py](monitor.py) 的全部内容复制粘贴进去。
4. 拉到页面底部，点击 **Commit changes** 提交。

### 第 2 个文件：.github/workflows/monitor.yml

1. 再次点击 **Add file → Create new file**。
2. 文件名输入框里**直接完整输入**这段路径（注意是带斜杠的，输入第一个 `/` 后 GitHub 会自动帮你建文件夹）：
   ```
   .github/workflows/monitor.yml
   ```
3. 把本项目 [.github/workflows/monitor.yml](.github/workflows/monitor.yml) 的全部内容复制粘贴进去。
4. 点击 **Commit changes** 提交。

---

## 五、配置 SendKey 密钥

1. 进入你的仓库页面，点击顶部 **Settings**。
2. 左侧菜单找到 **Secrets and variables → Actions**。
3. 点击绿色的 **New repository secret** 按钮。
4. 填写：
   - Name：`SENDKEY`（必须一字不差，全大写）
   - Secret：粘贴你刚才保存的 SendKey（`SCT...` 那串）
5. 点击 **Add secret** 保存。

---

## 六、手动运行一次，测试全流程

1. 进入仓库顶部 **Actions** 标签页。
2. 左侧点击 **汇川杯设备外借监控** 这个 workflow。
3. 右侧点击 **Run workflow** 按钮 → 确认分支 → 点击绿色 **Run workflow**。
4. 等待约 1 分钟，点击本次运行记录，查看 **monitor** 任务日志：
   - 看到"✓ 本次运行结束。"就说明跑通了；
   - 你的微信"方糖"公众号应该已收到一条推送。

---

## 七、之后会发生什么（自动运行）

- 每天北京时间 **09:30** 和 **21:30** 各自动运行一次（对应 cron `30 1,13 * * *` UTC）。
- 每次运行结果通过 cache 持久化在 `seen.json`，只推送**新出现**的命中条目，不会重复骚扰。
- 环境变量 `ALWAYS_NOTIFY=1`：即使没有命中也会收到一条"汇川杯监控正常：暂无设备外借消息"，让你知道监控还活着。

### 常见疑问

**Q：到了点没收到推送？**
定时触发可能有几分钟延迟，属于 GitHub 正常现象，等一会儿再看 Actions 日志。

**Q：突然不跑了？**
GitHub 规定仓库 **60 天无活动**会自动暂停定时任务。去 Actions 页手动 **Run workflow** 一次即可恢复。

**Q：想改关键词或推送频率？**
编辑 `monitor.py` 里的 `KEYWORDS`，或编辑 `.github/workflows/monitor.yml` 里的 `cron`（记得 cron 用的是 UTC 时间，北京时间 = UTC + 8 小时）。

**Q：怎么换成 pushplus？**
把 SENDKEY 的 secret 值换成 pushplus 的 token 即可，脚本会自动识别（不以 `SCT` 开头就走 pushplus）。
