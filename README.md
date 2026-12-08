# 云巡智检 CloudInspect

校园安全隐患识别与整改闭环平台。

用户上传现场照片 → 调用华为云 ModelArts MaaS 多模态模型识别可见隐患 → 匹配校园安全规则 →
生成待人工确认的工单 → 整改后上传新照片 → AI 双图复查 → 人工确认关闭。

参赛作品：华为 ICT 大赛创新赛 · 赛题一（基于华为云产品打造 AI 创新应用）。

## 复现步骤

> 待 D7 补全：环境要求、环境变量、三步启动、常见错误。

## 目录结构

```
backend/     FastAPI 服务（甲方）
frontend/    Vue 3 前端（乙方）
deploy/      Nginx / systemd / 部署脚本（甲方）
mock/        本地 mock 服务与 fixtures（甲方产出，乙方消费）
docs/        契约、架构、云验证记录、问题清单
content/     测试集、标注、规则库（乙方）
scripts/     工具脚本
```

## 分工

| 角色 | 负责目录 | 说明 |
|---|---|---|
| 甲方 | `backend/` `deploy/` `docs/` `mock/` | 后端、云资源、部署 |
| 乙方 | `frontend/` `content/` | 前端、素材、材料 |

契约见 [docs/API.md](docs/API.md)，冻结后只增不改。
