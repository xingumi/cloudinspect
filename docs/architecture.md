# 架构说明

> 甲方 D6 补全。先写结论，再画结构，不要反过来。

## 一句话

Vue 3 前端 → Nginx（静态 + 反代）→ FastAPI（ECS）→ 华为云 MaaS / RDS MySQL / DCS Redis / OBS。

## 组件职责

| 组件 | 职责 |
|---|---|
| Nginx | 托管前端构建产物；`/api` 反代到 FastAPI；gzip；关闭或限制 `/docs` |
| FastAPI | 9 个接口、状态机、文件校验、结构化输出校验、AI 日志落库 |
| ModelArts MaaS | 单图识别、规则约束生成、双图复查 |
| RDS MySQL | inspections / hazards / rules / rectifications / ai_logs |
| DCS Redis | 任务状态、重复提交去重锁 |
| OBS（私有桶） | 原图与整改图，只通过预签名 URL 访问 |
| 码道 CodeArts | 研发期辅助编程与云资源操作，非运行时组件 |

## 数据流

```
上传照片 → OBS 保存 → RDS 建巡检记录 → Redis 记任务状态 → MaaS 分析 → RDS 查规则
→ 模型生成 JSON → Pydantic 校验 → RDS 存待确认工单 → 人工确认
→ 上传整改照片 → OBS 保存 → 双图复查 → 人工关闭
```

## 待补

- [ ] 部署拓扑图（ECS / VPC / 安全组）
- [ ] 失败与降级路径说明
- [ ] 资源规格与费用
