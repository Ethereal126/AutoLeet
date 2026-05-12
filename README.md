# AutoLeet

AutoLeet 是一个面向 LeetCode 的自动提交工具。它会接管你已经登录好的 Chrome 浏览器，读取本地保存的题解文件，然后自动打开题目并提交代码。

## 适合做什么

- 批量提交本地已经整理好的 LeetCode 题解
- 自动跳过已经记录过的题目
- 用于把本地题解快速回填到 LeetCode

## 快速开始

1. 先手动启动 Chrome，并开启远程调试端口。

```bat
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="C:\ChromeDebugSession"
```

2. 在这个 Chrome 里手动登录 LeetCode，以避开leetcode官网的人机验证。

3. 确保 `problems/` 目录下已经有对应题目的 JSON 题解文件。

4. 运行程序：

```bat
python main.py
```

## 项目文件

- `main.py`：程序入口
- `app/browser_bridge.py`：接管已打开的 Chrome
- `app/auto_submitter.py`：自动填写并提交代码
- `app/problem_store.py`：读取题解和已完成记录
- `problems/`：本地题解文件目录
- `solved_problems.json`：已提交题目记录

## 说明

- 这个项目只保留自动提交主流程。
- 如果某道题已经写入 `solved_problems.json`，下次会自动跳过。