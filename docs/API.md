# 云巡智检 CloudInspect · 接口契约

> **状态：已冻结（D2）。** 任何字段变更必须同一次提交内更新本文件，并在文末「变更记录」加一行。
> 乙方只读本文件与 `mock/fixtures/`，不读后端源码。字段以本文件为准。

## 0. 通用约定

- 所有接口前缀 `/api`，仅 `/health` 例外。
- 请求与响应均为 `application/json`，上传接口除外（`multipart/form-data`）。
- 时间一律 ISO8601 带时区：`2026-12-10T21:30:00+08:00`。
- 图片一律返回 **预签名 URL**（10 分钟有效），永不返回桶的永久地址。
- 所有响应带响应头 `x-request-id`，便于查日志。
- 上传限制：`MAX_UPLOAD_MB`（默认 10），只接受 jpg / png / webp，同时校验扩展名与文件头。

### 统一错误格式

```json
{
  "error": {
    "code": "INVALID_IMAGE",
    "message": "只接受 jpg/png/webp"
  }
}
```

| 状态码 | 含义 | 典型 code |
|---|---|---|
| 400 | 参数或文件不合法 | `INVALID_IMAGE`、`INVALID_PARAM` |
| 404 | 资源不存在 | `NOT_FOUND` |
| 409 | 状态流转非法 | `INVALID_STATE` |
| 413 | 文件超限 | `FILE_TOO_LARGE` |
| 422 | 校验失败 | `VALIDATION_ERROR` |
| 500 | 服务端异常 | `INTERNAL_ERROR` |
| 503 | 依赖不可用（OBS/MaaS/Redis） | `STORAGE_UNAVAILABLE`、`MODEL_UNAVAILABLE` |

### 业务状态机

```
pending → analyzed → confirmed → rectifying → reviewed → closed
```

非法流转返回 `409`，响应体需说明当前状态与允许的下一状态：

```json
{"error": {"code": "INVALID_STATE", "message": "当前状态 analyzed，只允许流转到 confirmed 或 failed"}}
```

---

## 1. POST /api/inspections

创建巡检：上传现场照片。

**请求** `multipart/form-data`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| file | File | 是 | jpg/png/webp，≤ MAX_UPLOAD_MB |
| location | String | 否 | 拍摄地点，缺省为「未填写」 |

**响应 200**

```json
{
  "inspection_id": 1024,
  "task_id": "t_8f3a1c",
  "image_url": "https://obs...signed",
  "status": "pending",
  "created_at": "2026-12-10T21:30:00+08:00"
}
```

**错误**：400 非图片 / 413 超限 / 503 存储不可用

---

## 2. GET /api/inspections?limit=10

巡检列表，按 `created_at` 倒序。

**响应 200**

```json
{
  "items": [
    {
      "id": 1024,
      "location": "三号教学楼一层",
      "status": "analyzed",
      "category": "消防设施遮挡",
      "risk_level": "medium",
      "created_at": "2026-12-10T21:30:00+08:00",
      "image_url": "https://obs...signed"
    }
  ]
}
```

`limit` 默认 10，最大 50。空列表返回 `{"items": []}`。

---

## 3. GET /api/inspections/{id}

巡检详情（含隐患、AI 诊断、整改）。

**响应 200**

```json
{
  "id": 1024,
  "location": "三号教学楼一层",
  "image_key": "inspections/202612/8f3a1c.jpg",
  "image_url": "https://obs...signed",
  "status": "confirmed",
  "created_at": "2026-12-10T21:30:00+08:00",
  "hazard": {
    "id": 55,
    "category": "消防设施遮挡",
    "risk_level": "medium",
    "description": "消火栓前堆放松散纸箱",
    "visual_evidence": "纸箱遮挡消火栓取用空间",
    "matched_rule_id": "FIRE-001",
    "matches": [
      {
        "rule_id": "FIRE-001",
        "rule_text": "消火栓周围 1 米内不得堆放物品",
        "source": "校内消防管理规定 第 3 条"
      }
    ],
    "suggestion": "清理遮挡物，保持取用通道畅通",
    "needs_human_review": false,
    "confirmed_at": "2026-12-10T21:40:00+08:00"
  },
  "ai": {
    "model_id": "pangu-multimodal-xxx",
    "latency_ms": 3120,
    "result_status": "ok"
  },
  "rectification": {
    "id": 7,
    "after_image_url": "https://obs...signed",
    "status": "rectifying",
    "review_result": null
  }
}
```

`hazard` / `rectification` 尚未产生时为 `null`。

**错误**：404

---

## 4. GET /api/tasks/{task_id}

任务状态，前端轮询用。

**响应 200**

```json
{
  "task_id": "t_8f3a1c",
  "state": "done",
  "inspection_id": 1024,
  "message": "识别完成",
  "updated_at": "2026-12-10T21:31:00+08:00"
}
```

`state` 取值：`pending` / `running` / `done` / `failed`。
`failed` 时 `message` 需给出可读原因（如「模型返回非法 JSON，已转人工」）。

**错误**：404

---

## 5. POST /api/hazards/{id}/confirm

人工确认隐患，可调整类别与风险等级。

**请求**

```json
{"category": "消防设施遮挡", "risk_level": "high"}
```

两个字段均可选；不传则沿用 AI 结果。

**响应 200**

```json
{
  "id": 55,
  "category": "消防设施遮挡",
  "risk_level": "high",
  "confirmed_at": "2026-12-10T21:40:00+08:00",
  "status": "confirmed"
}
```

**错误**：404 隐患不存在；409 已确认过（状态非 `analyzed`）

---

## 6. POST /api/rectifications

提交整改后的照片。

**请求** `multipart/form-data`

| 字段 | 类型 | 必填 |
|---|---|---|
| hazard_id | Int | 是 |
| file | File | 是 |

**响应 200**

```json
{
  "rectification_id": 7,
  "hazard_id": 55,
  "after_image_url": "https://obs...signed",
  "status": "rectifying",
  "created_at": "2026-12-10T22:00:00+08:00"
}
```

**错误**：404 / 409（隐患未确认）/ 413

---

## 7. POST /api/rectifications/{id}/review

双图复查。

**响应 200**

```json
{
  "comparable": true,
  "still_exists": false,
  "new_issues": [],
  "evidence_sufficient": true,
  "needs_human_review": false,
  "status": "reviewed"
}
```

| 字段 | 含义 |
|---|---|
| comparable | 两张是否同位置、可比 |
| still_exists | 原问题是否仍存在 |
| new_issues | 新发现的问题（字符串数组，无则空） |
| evidence_sufficient | 证据是否足以支持结论 |
| needs_human_review | 是否必须人工判断 |

`comparable=false` 或 `evidence_sufficient=false` 时，后端必须强制 `needs_human_review=true`。

**错误**：404 / 409 / 503 模型不可用

---

## 8. POST /api/rectifications/{id}/close

人工关闭工单。仅人工可调用，模型不得自主关闭。

**响应 200**

```json
{"id": 7, "status": "closed", "closed_at": "2026-12-10T22:10:00+08:00"}
```

**错误**：404 / 409（未复查不能关闭）

---

## 9. GET /health

```json
{"status": "ok", "time": "2026-12-10T21:30:00+08:00"}
```

---

## 附录 A：数据表

| 表 | 字段 |
|---|---|
| inspections | id BIGINT PK, location VARCHAR(200), image_key VARCHAR(300), status VARCHAR(20), created_at DATETIME, updated_at DATETIME |
| hazards | id BIGINT PK, inspection_id BIGINT, category VARCHAR(50), risk_level VARCHAR(10), description TEXT, visual_evidence TEXT, matched_rule_id VARCHAR(50), needs_human_review TINYINT(1), confirmed_at DATETIME |
| rules | id BIGINT PK, rule_id VARCHAR(50) UNIQUE, category VARCHAR(50), risk_level VARCHAR(10), rule_text TEXT, source VARCHAR(200), enabled TINYINT(1) |
| rectifications | id BIGINT PK, hazard_id BIGINT, after_image_key VARCHAR(300), status VARCHAR(20), review_result JSON, created_at DATETIME, closed_at DATETIME |
| ai_logs | id BIGINT PK, task_id VARCHAR(64), model_id VARCHAR(100), latency_ms INT, result_status VARCHAR(20), created_at DATETIME |

## 附录 B：模型输出 JSON

单图识别与规则约束共用：

```json
{
  "has_hazard": true,
  "category": "消防设施遮挡",
  "suggested_risk_level": "medium",
  "visual_evidence": "纸箱遮挡消火栓取用空间",
  "matched_rule_id": "FIRE-001",
  "suggestion": "清理遮挡物，保持取用通道畅通",
  "needs_human_review": true
}
```

- `category` 取值域：通道堵塞 / 消防设施遮挡 / 物品堆放异常 / 地面积水 / 用电环境异常 / 无隐患 / 无法判断
- `suggested_risk_level` 取值域：low / medium / high
- `matched_rule_id` 只能来自注入的规则白名单，匹配不到填 `null` 且 `needs_human_review=true`

双图复查输出见第 7 节响应体（去掉 `status` 字段）。

---

## 变更记录

| 日期 | 改了什么 | 为什么 | 谁 |
|---|---|---|---|
| 2026-12-08 | 首次冻结 | 甲方乙方开工基准 | 甲方 |
