# RustBlock

[下载 v0.3.0 安装包](https://github.com/QmQsun/RustBlock/releases/download/v0.3.0/RustBlock-0.3.0.zip) · [English](README.md) · [版本记录](https://github.com/QmQsun/RustBlock/releases)

适用于桌面 Chrome 和 Microsoft Edge 的本地广告与追踪过滤扩展。Rust 在构建时编译清单，浏览时由浏览器的原生规则引擎过滤请求。无需安装 Rust 即可使用发布包。

## 安装与更新

1. 下载 **RustBlock-0.3.0.zip**，解压到固定位置。GitHub 自动生成的 Source code 包需要先构建。
2. 打开 `chrome://extensions/` 或 `edge://extensions/`，开启开发者模式。
3. 点击「加载已解压的扩展程序」，选择包含 `manifest.json` 的文件夹。固定扩展图标，刷新已打开的网页。

建议用单独的浏览器配置试用，避免多个拦截器干扰。此版本手动更新。下载新版本后替换原目录内容，在扩展管理页点击「重新加载」。

## 遇到网页异常时

- 先关闭「加强追踪拦截」，全局停用 HaGeZi 补充规则，保留基础过滤。补充规则可能会拦截 BootCDN 和 Staticfile 等公共资源。
- 仍有问题时，点击「在此网站暂停」。设置适用于当前域名及其子域名。可以在「已暂停的网站」逐条移除例外。变更后刷新相关页面。
- 弹窗跟随浏览器语言，支持中文和英文。只做网络过滤，未实现广告空位隐藏或视频网站专项处理。部分过滤规则和例外语法不支持。

## 隐私与权限

浏览器通过 `declarativeNetRequest` 执行规则，保存本地网站例外。点击图标时，弹窗通过 `activeTab` 读取当前网址，仅用域名设置例外。没有后台常驻服务，不向网页注入脚本，不上传浏览记录，运行时不联网更新清单。

## 构建与验证

准备 Python 3.11+、curl 和支持 Rust 2021 edition 的 rustc。运行 `python Tools/build.py` 下载最新清单、执行 Rust 测试并生成 `Output/RustBlock` 和 ZIP。要使用发布时的清单，请解压 Release 中的 **RustBlock-0.3.0-Source.zip**，运行 `python Tools/build.py --offline`。

可选浏览器测试需要 Python Playwright、cryptography 和已安装的桌面浏览器。运行 `python Tests/popup.py chrome msedge`，也可以只指定一个浏览器。测试使用临时配置和本机模拟响应，先加载原始安装包，再用额外授权的测试副本验证弹窗。已在 Windows 上的 Chrome 159 和 Edge 159 验证。真实网站兼容性因页面和规则而异。

## 授权

自有代码和文档使用 [MITNC-1.0](LICENSE)，包含针对 Anthropic 的排除条款，具体范围见协议第 2 节。第三方过滤数据保留各自许可，MITNC 排除条款不适用于这些数据。EasyList 系列及其衍生基础清单按 CC BY-SA 3.0 分发，HaGeZi Multi LIGHT 及独立补充清单按 GPLv3 分发。详见[第三方声明](Extension/NOTICE.txt)。
