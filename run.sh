#!/usr/bin/env bash
# 串口调试工具启动器
# 默认 python3 指向 python@3.14(不带 _tkinter),这里强制走 python3.13

set -e

# 定位解释器:优先 Homebrew 绝对路径,失败再走 PATH
PY="/opt/homebrew/bin/python3.13"
if [ ! -x "$PY" ]; then
  PY="$(command -v python3.13 || true)"
fi

if [ -z "$PY" ] || [ ! -x "$PY" ]; then
  echo "错误: 未找到 python3.13" >&2
  echo "请运行: brew install python@3.13 python-tk@3.13" >&2
  exit 1
fi

# 检查 tkinter(GUI 必需)
if ! "$PY" -c "import tkinter" 2>/dev/null; then
  echo "错误: python3.13 缺少 tkinter 扩展" >&2
  echo "请运行: brew install python-tk@3.13" >&2
  exit 1
fi

# 检查 pyserial(串口通信必需)
if ! "$PY" -c "import serial" 2>/dev/null; then
  echo "错误: 缺少 pyserial" >&2
  echo "请运行: $PY -m pip install --user pyserial" >&2
  exit 1
fi

# 切到脚本所在目录,保证 serial_tool.py 相对路径可解析
cd "$(dirname "$0")"

exec "$PY" serial_tool.py "$@"
