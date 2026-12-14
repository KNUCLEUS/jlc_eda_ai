# api 服务层

职责：给前端提供解析、图查询、解释接口。

## 待实现

- [ ] `POST /parse`：导入工程/网表，返回 parse id；
- [ ] `GET /graph/{id}`：返回图结构；
- [ ] `POST /explain`：传入图元 id，返回解释或拒答；
- [ ] `GET /health`。

## 约定

- 所有接口返回 JSON；
- 解释结果必须含 `reject` 字段；
- 不持久化用户工程原件（只读）。