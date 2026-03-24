#!/bin/bash
# 定时爬虫任务 - 每小时执行
# 使用crontab配置

# 添加定时任务：
# crontab -e
# 0 * * * * /usr/bin/python3 /home/zzy/.openclaw/workspace/workspace-chem/crawler_scheduler.py >> /home/zzy/.openclaw/workspace/workspace-chem/logs/cron.log 2>&1

# 当前定时任务状态
PYTHON_PATH="/usr/bin/python3"
SCRIPT_PATH="/home/zzy/.openclaw/workspace/workspace-chem/crawler_scheduler.py"
LOG_PATH="/home/zzy/.openclaw/workspace/workspace-chem/logs/cron.log"

echo "定时爬虫配置："
echo "脚本: $SCRIPT_PATH"
echo "日志: $LOG_PATH"
echo "频率: 每小时整点执行"
echo ""
echo "安装定时任务命令:"
echo "crontab -e"
echo "然后添加以下行:"
echo "0 * * * * $PYTHON_PATH $SCRIPT_PATH >> $LOG_PATH 2>&1"
