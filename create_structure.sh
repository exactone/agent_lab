#!/bin/bash

# 創建 langraph-chatbot 目錄結構的腳本
# 使用方法: bash create_langraph_structure.sh

echo "開始創建 langraph-chatbot 目錄結構..."

# 創建主目錄
mkdir -p langraph-chatbot

# 進入主目錄
cd langraph-chatbot

# 創建 .claude 目錄及其子目錄
echo "創建 .claude 目錄..."
mkdir -p .claude/{coordinator,product-manager,backend-engineer,frontend-engineer,integration-engineer}

# 創建 coordinator 文件
touch .claude/coordinator/INSTRUCTIONS.md
touch .claude/coordinator/CONTEXT.md

# 創建 product-manager 文件
touch .claude/product-manager/INSTRUCTIONS.md
touch .claude/product-manager/requirements.md

# 創建 backend-engineer 文件
touch .claude/backend-engineer/INSTRUCTIONS.md
touch .claude/backend-engineer/backend-architecture.md

# 創建 frontend-engineer 文件
touch .claude/frontend-engineer/INSTRUCTIONS.md
touch .claude/frontend-engineer/component-specs.md

# 創建 integration-engineer 文件
touch .claude/integration-engineer/INSTRUCTIONS.md
touch .claude/integration-engineer/integration-patterns.md
touch .claude/integration-engineer/async-handling.md
touch .claude/integration-engineer/streaming-guide.md

# 創建其他目錄
echo "創建項目目錄..."
mkdir -p backend
mkdir -p frontend

# 創建根目錄文件
touch docker-compose.yml
touch README.md

echo "✓ 目錄結構創建完成！"
echo ""
echo "目錄結構："
tree -a -L 3 2>/dev/null || find . -print | sed -e 's;[^/]*/;|____;g;s;____|; |;g' | head -30

echo ""
echo "位置: $(pwd)"