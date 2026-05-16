# _*_  encoding:utf-8 _*_
# ProjectName: datasets_handle_platform
# FileName: query_metrics
# Autor: Lewis
# Date: 2026/5/15 14:32
import sqlite3
import yaml
import json

from config.config_paths import  METRICS_PATH, DB_PATH, METRICS_OUTPUT_PATH

def build_query(metric_def, conn):
    # 运算符映射
    op_map = {
        'eq': '=',
        'ne': '!=',
        'gt': '>',
        'ge': '>=',
        'lt': '<',
        'le': '<=',
        'in': 'IN',
        'like': 'LIKE',
    }

    fields = metric_def['group_by'] + [
        f"{metric_def['aggregation']['func']}({metric_def['aggregation']['field']}) as {metric_def['aggregation']['output_name']}"
    ]
    query = f"SELECT {', '.join(fields)} FROM {metric_def['source']}"

    where_clauses = []
    for f in metric_def.get('filters', []):
        sql_op = op_map.get(f['op'], f['op'])  # 转换为 SQL 运算符
        value = f['value']
        # 简单处理：字符串值加引号（生产环境建议参数化查询）
        if isinstance(value, str):
            value = f"'{value}'"
        where_clauses.append(f"{f['field']} {sql_op} {value}")

    if where_clauses:
        query += " WHERE " + " AND ".join(where_clauses)

    query += " GROUP BY " + ", ".join(metric_def['group_by'])

    if 'order_by' in metric_def:
        order = ", ".join([f"{o['field']} {o['direction']}" for o in metric_def['order_by']])
        query += f" ORDER BY {order}"
    if 'limit' in metric_def:
        query += f" LIMIT {metric_def['limit']}"

    return query

def main():
    # 读取配置文件
    config = yaml.safe_load(open(METRICS_PATH, encoding='utf-8'))
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    results = {}
    for m in config['metrics']:
        print(m)
        sql = build_query(m, conn)
        print(f"执行指标 [{m['name']}]: {sql}")
        cursor = conn.execute(sql)
        rows = [dict(row) for row in cursor.fetchall()]
        # 后处理
        if 'post_transform' in m:
            # 简单执行，如单位转换
            for row in rows:
                expr = m['post_transform']
                # 在安全环境下 eval
                row[m['aggregation']['output_name']] = eval(expr, {"round": round, "__builtins__": {}}, row)
        results[m['name']] = {
            "description": m['description'],
            "data": rows
        }
    with open(METRICS_OUTPUT_PATH, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print("指标结果已保存到 metrics_output.json")
    conn.close()

if __name__ == '__main__':
    main()
