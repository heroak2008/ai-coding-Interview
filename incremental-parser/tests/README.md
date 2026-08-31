# 验收测试说明

本目录包含增量协议解析器的验收测试。

## Python

```bash
cd tests/python
python acceptance_test.py
```

已提供 4 个基础用例，候选人需扩展至 **6 个以上**。

## Go

```bash
cd tests/go
go test -v
```

已提供 4 个基础用例，候选人需扩展至 **6 个以上**。

## 建议扩展的测试方向

- KvParser 键值对格式解析
- 混合格式文件中各格式行数统计
- 空文件处理
- 畸形行跳过