# _*_  encoding:utf-8 _*_
# ProjectName: datasets_handle_platform
# FileName: pipeline
# Autor: Lewis
# Date: 2026/5/15 14:32
import sqlite3
import pandas as pd
import yaml
import os

from config.config_paths import SOURCE_MAPPING_PATH, DB_PATH, CURRENT_PROJECT_ROOT



def load_config(path):
    with open(path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def apply_transforms(df, transforms):
    """对 DataFrame 逐列应用配置的转换规则"""
    for col, rule in transforms.items():
        if col not in df.columns:
            print(f"警告：列 {col} 不存在，跳过转换")
            continue
        if 'map' in rule:
            # 枚举映射
            mapping = rule['map']
            df[col] = df[col].map(mapping).fillna(df[col])
        elif 'custom' in rule:
            # 自定义转换函数（如根据另一列单位换算）
            # 这里用 exec 动态执行，生产环境应更安全处理
            code = rule['custom']
            local_vars = {'df': df, 'pd': pd}
            exec(code, {}, local_vars)
            convert_func = local_vars.get('convert')
            if convert_func:
                # 假设自定义函数应用于整个 DataFrame 生成新列
                # 简化：这里只处理 size 转换等
                pass  # 实际需更健壮
        # 其他表达式转换可用 eval 实现
    return df



def main():
    config = load_config(SOURCE_MAPPING_PATH)
    standard = config['standard_columns']

    # 连接 SQLite（可换 PostgreSQL）
    conn = sqlite3.connect(DB_PATH)

    # 动态创建 ODS 表并导入 CSV
    for src in config['sources']:
        src_path = CURRENT_PROJECT_ROOT / src['file']
        # print("src_path:", src_path)
        df = pd.read_csv(src_path)
        table_name = f"ods_{src['name']}"
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        print(f"导入 {src['file']} 到 {table_name}")

    # 清洗写入 DWD
    dwd_frames = []
    for src in config['sources']:
        # print("src:", f'ods_{src['name']}')
        df = pd.read_sql(f"SELECT * FROM ods_{src['name']}", conn)
        raw_df = df.copy()
        # 字段重命名
        df.rename(columns=src['mapping'], inplace=True)
        # 只保留标准列（忽略额外列）
        cols_to_keep = [col for col in standard if col in df.columns]
        # print("cols_to_keep:", cols_to_keep)
        df = df[cols_to_keep]
        # 应用转换
        transforms = src.get('transforms', {})
        # 处理普通映射和表达式
        for col, rule in transforms.items():
            # print("col:", col, rule)
            if col not in df.columns:
                continue
            if 'map' in rule:
                df[col] = df[col].map(rule['map']).fillna(df[col])
            # 处理表达式转换
            elif 'expr' in rule:
                df[col] = eval(rule['expr'], {'pd': pd, 'df': df})
            elif 'custom' in rule:
                # 执行自定义转换
                code = rule['custom']
                # 安全的做法：定义函数后调用
                local_vars = {}
                exec(code, {'pd': pd, 'int': int, 'float': float}, local_vars)
                func = local_vars.get('convert')
                # print(df.columns)
                # print("test:", df.head(2))
                if func:
                    df['size_unit'] = raw_df['size_unit']
                    df[col] = df.apply(func, axis=1)
                else:
                    # 也可能是表达式
                    df[col] = eval(code, {'pd': pd, 'df': df, 'value': df[col]})
        # 统一空值处理
        df.fillna('', inplace=True)
        dwd_frames.append(df)

    dwd = pd.concat(dwd_frames, ignore_index=True)
    # 确保列类型
    dwd['file_size_bytes'] = pd.to_numeric(dwd['file_size_bytes'], errors='coerce').fillna(0).astype(int)
    dwd.to_sql('dwd_assets', conn, if_exists='replace', index=False)
    print(f"DWD 层写入完成，共 {len(dwd)} 条记录")

    # 验证查询
    cursor = conn.execute("SELECT count(*) FROM dwd_assets")
    print(f"总素材数: {cursor.fetchone()[0]}")
    cursor = conn.execute("SELECT * FROM dwd_assets LIMIT 10")
    for row in cursor.fetchall():
        print(row)

    conn.close()


if __name__ == '__main__':
    main()