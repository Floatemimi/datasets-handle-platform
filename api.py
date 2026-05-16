# _*_  encoding:utf-8 _*_
# ProjectName: datasets_handle_platform
# FileName: api
# Autor: Lewis
# Date: 2026/5/15 14:33
from flask import Flask, jsonify, request, Response, render_template
import yaml, json
import sqlite3
from config.config_paths import  METRICS_PATH, DB_PATH

app = Flask(__name__)

app.config['JSON_AS_ASCII'] = False # 全局防止中文转义

config = yaml.safe_load(open(METRICS_PATH, 'r', encoding='utf-8'))
conn = sqlite3.connect(DB_PATH, check_same_thread=False)
conn.row_factory = sqlite3.Row

def find_metric(name):
    return next((m for m in config['metrics'] if m['name'] == name), None)

def execute_metric(metric_def, extra_filters=None):
    # 复用之前的 build_query 逻辑
    from query_metrics import build_query
    query = build_query(metric_def, conn)

    # 简单支持额外过滤（实际应参数化）
    params = []
    if extra_filters:
        print("extra_filters01:", extra_filters)
        # 收集相同 key 的值，用于构建 IN 查询
        from collections import defaultdict
        filter_groups = defaultdict(list)
        for k, v in extra_filters.items():
            filter_groups[k].append(v)

        conditions = []
        for k, values in filter_groups.items():
            if len(values) == 1:
                # 单个值: column = ?
                conditions.append(f"{k} = ?")
                params.append(values[0])
            else:
                # 多个值: column IN (?, ?...)
                placeholders = ', '.join(['?'] * len(values))
                conditions.append(f"{k} IN ({placeholders})")
                params.extend(values)

        if conditions:
            query += " AND " + " AND ".join(conditions)

        # 使用参数化执行，彻底杜绝 SQL 注入
    cur = conn.execute(query, params)
    return [dict(row) for row in cur.fetchall()]

@app.route('/metrics', methods=['GET'])
def list_metrics():
    result = [{
        'name': m['name'],
        'description': m['description'],
        'source': m['source'],
        'aggregation': m['aggregation'],
        f"url_{m['name']}": request.url_root + f"home/metrics/{m['name']}"
    } for m in config['metrics']]
    json_str = json.dumps(result, ensure_ascii=False)
    return Response(
        json_str,
        mimetype='application/json; charset=utf-8',
        status=200
    )

@app.route('/metrics/<name>', methods=['GET'])
def get_metric(name):
    metric = find_metric(name)
    if not metric:
        return jsonify({'error': 'Metric not found'}), 404
    extra_filters = request.args.get('filters')
    # print("extra_filters:", extra_filters)
    filter_dict = {}
    if extra_filters:
        # 简单解析 filters=uploader:张三 形式
        for part in extra_filters.split(','):
            part = part.strip()  # 先去除整体前后的空格
            if not part:  # 跳过空字符串
                continue

            if ':' not in part:
                continue  # 容错：跳过不符合 k:v 格式的部分

            # 【关键修改】：限制只分割第一个冒号
            k, v = part.split(':', 1)

            filter_dict[k.strip()] = v.strip()
    # print("filter_dict:", filter_dict)
    data = execute_metric(metric, filter_dict)
    result = {
        'name': metric['name'],
        'description': metric['description'],
        'filters_used': filter_dict, # 返回实际使用的过滤条件，方便前端展示
        'data': data
    }
    json_str = json.dumps(result, ensure_ascii=False)
    return Response(
        json_str,
        mimetype='application/json; charset=utf-8',
        status=200
    )

@app.route('/home/metrics/<name>')
def test_metric_page(name):
    return render_template('home.html', metric_name=name)

if __name__ == '__main__':

    app.run(debug=True)