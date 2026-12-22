# 实验 001：将 X 收藏写入 Notion 并验证去重

## 实验问题

Muse 能否读取 X 主号收藏、提取关键字段写入 Notion `01 Resource Inbox` 资料库，且重复执行不会产生重复记录？

## 时间预算

30 分钟。到时仍未跑通，记录阻塞点并停止。

## 前置条件

- Muse 能够只读访问 X 主号收藏。
- 已建立 Notion `01 Resource Inbox` 数据库并具备写入权限。
- 不删除 X 原收藏，不修改手写知识内容。

## 测试字段

- `Name`：中文标题
- `Source ID`：X 帖子唯一 ID（文本，去重主键）
- `Source URL` / `External URL`：原帖链接 / 外部链接
- `Author`：原作者
- `AI Summary`：中文摘要
- `Category` / `Value Score` / `Recommendation`：分类、评分与分流结果
- `Access Status`：读取完整度

## 测试步骤

1. 读取最近 10 条 X 主号收藏。
2. 提取字段并进行六维评分三分流（精选 / 资料库 / 归档）。
3. 写入 Notion 资料库，核对字段完整性与记录条数。
4. 再次同步同一批收藏，以 `Source ID` 查询去重，确认第二次同步新增为 0。

## 验收条件

- [x] 能读到最近收藏的标题、作者、链接与帖子 ID。
- [x] 写入 Notion 资料库字段完整，失败数为 0。
- [x] 隔离测试验证 `Source ID` 查询去重路径有效。
- [ ] 真实收藏的第二次增量同步新增为 0（待下次运行验证）。

## 实验结果

详见 [results.md](./results.md)。
