# 数据平台作业

## 启动步骤

1. 安装依赖：`pip install pandas pyyaml flask`
2. 将三份 CSV 放入 `data/` 目录
3. 运行导入程序：`python pipeline.py`
4. 运行指标查询：`python query_metrics.py`，结果见 `metrics_output.json`
5. （可选）启动 API：`python api.py`，访问 http://localhost:5000/metrics

## 运行命令

- 数据导入与分层：`python pipeline.py`
- 指标计算：`python query_metrics.py`
- API 服务：`python api.py`
