# AI 團隊自動化協作規則

## 核心規則
當任何 agent 完成任務後，**必須**在回應的最後加入觸發指令。

## 觸發指令格式

### 單一 Agent 觸發
在回應最後加入：
```
---
[NEXT_AGENT]
Agent: .claude/product-manager
Task: 根據 coordination-log.md 撰寫詳細需求文件
Context: .claude/coordinator/coordination-log.md
[/NEXT_AGENT]
```

### 多個 Agent 並行觸發
```
---
[PARALLEL_AGENTS]
- Agent: .claude/backend-engineer
  Task: 設計後端架構
  Context: .claude/product-manager/requirements.md
  
- Agent: .claude/frontend-engineer
  Task: 設計前端架構
  Context: .claude/product-manager/requirements.md
  
- Agent: .claude/integration-engineer
  Task: 設計整合方案
  Context: .claude/product-manager/requirements.md
[/PARALLEL_AGENTS]
```

### 條件觸發（等待其他 agent 完成）
```
---
[WAIT_AND_TRIGGER]
WaitFor: backend-engineer, frontend-engineer, integration-engineer
AllComplete: true
ThenTrigger:
  Agent: .claude/coordinator
  Task: 審查所有架構設計
  Context: .claude/*/architecture.md
[/WAIT_AND_TRIGGER]
```

## 標準工作流程

### Phase 1: 需求定義
1. **Coordinator** 分析需求
   - 輸出: coordination-log.md
   - 觸發: Product Manager

2. **Product Manager** 撰寫需求
   - 輸出: requirements.md, api-specs.md, user-stories.md
   - 觸發: Backend Engineer, Frontend Engineer, Integration Engineer (並行)

### Phase 2: 架構設計
3. **Backend Engineer** 設計後端架構
   - 輸出: backend-architecture.md
   - 觸發: 等待其他 engineer + 通知 Coordinator

4. **Frontend Engineer** 設計前端架構
   - 輸出: frontend-architecture.md, component-specs.md
   - 觸發: 等待其他 engineer + 通知 Coordinator

5. **Integration Engineer** 設計整合方案
   - 輸出: async-handling.md, streaming-guide.md
   - 觸發: 等待其他 engineer + 通知 Coordinator

6. **Coordinator** 審查架構
   - 檢查: 所有架構文件
   - 觸發: Integration Engineer (建立基礎設施)

### Phase 3: 開發實作
7. **Integration Engineer** 建立基礎設施
   - 輸出: docker-compose.yml, celery 配置
   - 觸發: Backend Engineer

8. **Backend Engineer** 實作後端
   - 輸出: backend/ 目錄完整程式碼
   - 觸發: Frontend Engineer

9. **Frontend Engineer** 實作前端
   - 輸出: frontend/src/ 完整程式碼
   - 觸發: Integration Engineer

10. **Integration Engineer** 整合測試
    - 輸出: 測試報告, README.md
    - 觸發: Coordinator

11. **Coordinator** 最終審查
    - 輸出: 最終報告
    - 流程結束

## 自動執行關鍵字
當用戶輸入包含以下關鍵字時，自動啟動對應流程：

- "開發新專案" → 完整開發流程
- "需求分析" → Phase 1 only
- "架構設計" → Phase 2 only
- "開始實作" → Phase 3 only
- "全自動" → 完整流程，無需人類確認

## Agent 間溝通協議
- 每個 agent 必須讀取 Context 中指定的檔案
- 每個 agent 完成後必須產出明確的檔案
- 檔案必須寫入各自的 .claude/[agent-name]/ 目錄
- 使用 [NEXT_AGENT] 標記觸發下一個 agent