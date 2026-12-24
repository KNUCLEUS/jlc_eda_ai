# api 服务层

当前阶段不提供 Web API，解析与解释通过 CLI 使用：

```powershell
py -3 -m src.cli parse "工程目录或网表"
py -3 -m src.cli explain "工程目录或网表"
```

## 后续可选规划（当前未实现）

- [ ] `POST /parse`：导入工程/网表，返回 parse id；
- [ ] `GET /graph/{id}`：返回图结构；
- [ ] `POST /explain`：传入图元 id，返回解释或拒答；
- [ ] `GET /health`。