项目：《云巡智检 CloudInspect》—— 校园安全隐患识别与整改闭环平台

一、技术栈（不得替换）
Python 3.11 + FastAPI + SQLAlchemy 2.x + Pydantic v2 + uvicorn
华为云 RDS MySQL / DCS Redis / OBS 私有桶 / ModelArts MaaS 多模态模型
前端 Vue 3 + Vite + Element Plus + Axios
部署：华为云 ECS + Nginx + systemd

二、范围（不得扩大）
5 张表：inspections / hazards / rules / rectifications / ai_logs
9 个接口：见 docs/API.md
不做：登录鉴权、多租户、移动端、模型训练与微调、多智能体、数据大屏、消息队列、定时任务

三、编码规则
1. 改代码前先读 README.md、docs/API.md 与相关模块，先给实施计划再动手
2. 一次只做一个可验证的小功能，禁止一次性生成整个项目
3. 不改接口契约、不改表结构；确需变更先提出理由并等待确认
4. 不新增第三方依赖，确需新增先说明理由与替代方案
5. 密钥只从环境变量读取；代码、日志、报错中不得出现 AK/SK、API Key、完整 base64
6. 不编造云服务 SDK、接口名、参数；不确定就停下来列问题
7. 不用 Mock、随机数、假结果冒充真实调用；测试替身必须在文件名、日志与汇报中标注 mock
8. 每次修改必须实际运行，贴真实输出；禁止「应该可以」「已修复」这类结论
9. 提交信息用中文：feat/fix/docs/chore: 一句话说明改了什么

四、禁止事项
- 模型名、Endpoint、桶名、实例地址一律不硬编码
- 数据库与 Redis 不暴露公网；OBS 桶不设公共读
- 不提交 .env、.codeartsdoer/、.security/、evidence/ 下的原始照片

五、协作边界
- 甲方只改 backend/、deploy/、docs/、mock/；乙方只改 frontend/、content/
- 不读、不改对方目录下的文件
- 发现对方问题，写进 docs/integration-issues.md，格式：日期 / 提出方 / 问题 / 期望行为
- 契约冻结在 docs/API.md，任何字段变更必须同一次提交内更新它，并在末尾「变更记录」加一行
