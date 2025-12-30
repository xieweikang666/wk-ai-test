"""
图表生成模块
使用 Matplotlib 生成各种类型的图表
"""
import os
from datetime import datetime
from typing import Optional, List, Dict, Any
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # 非交互式后端
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from config.settings import settings


# 设置中文字体
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# 运营商名称映射表（英文 -> 中文）
ISP_NAME_MAPPING = {
    "chinatelecom": "中国电信",
    "chinamobile": "中国移动",
    "chinaunicom": "中国联通",
    "chinatietong": "中国铁通"
}


def ensure_static_dir():
    """确保 static 目录存在"""
    if not os.path.exists(settings.STATIC_DIR):
        os.makedirs(settings.STATIC_DIR)


def draw_chart(
    df: pd.DataFrame,
    chart_type: str = "line",
    x_column: Optional[str] = None,
    y_columns: Optional[List[str]] = None,
    title: Optional[str] = None,
    xlabel: Optional[str] = None,
    ylabel: Optional[str] = None
) -> str:
    """
    生成图表并保存到 static 目录
    
    Args:
        df: 数据 DataFrame
        chart_type: 图表类型 (line, bar, scatter, histogram, pie)
        x_column: X 轴列名
        y_columns: Y 轴列名列表（支持多列）
        title: 图表标题
        xlabel: X 轴标签
        ylabel: Y 轴标签
        
    Returns:
        图表文件路径（相对于根目录）
    """
    if df.empty:
        raise ValueError("数据框为空，无法生成图表")
    
    ensure_static_dir()
    
    # 自动选择列
    if x_column is None:
        # 尝试找到时间列
        time_cols = ['timestamp', 'time', 'date', 'datetime']
        for col in time_cols:
            if col in df.columns:
                x_column = col
                break
        
        # 如果没有时间列，使用索引
        if x_column is None:
            x_column = df.index.name if df.index.name else "index"
            df = df.reset_index()
    
    if y_columns is None:
        # 自动选择数值列
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
        if x_column in numeric_cols:
            numeric_cols.remove(x_column)
        y_columns = numeric_cols[:3]  # 最多显示3列
    
    if not y_columns:
        raise ValueError("没有可用的数值列用于绘图")
    
    # 创建图表
    fig, ax = plt.subplots(figsize=(12, 6))
    
    # 处理时间列
    x_data = df[x_column]
    if x_column in ['timestamp'] and df[x_column].dtype in ['int64', 'int32']:
        # 转换时间戳为 datetime
        x_data = pd.to_datetime(df[x_column], unit='s')
    
    # 绘制不同类型的图表
    if chart_type == "line":
        for y_col in y_columns:
            ax.plot(x_data, df[y_col], marker='o', label=y_col, linewidth=2, markersize=4)
        ax.legend()
        
    elif chart_type == "bar":
        x_pos = range(len(df))
        width = 0.8 / len(y_columns)
        for i, y_col in enumerate(y_columns):
            offset = (i - len(y_columns) / 2) * width
            ax.bar([p + offset for p in x_pos], df[y_col], width, label=y_col)
        ax.set_xticks(x_pos)
        ax.set_xticklabels(x_data, rotation=45, ha='right')
        ax.legend()
        
    elif chart_type == "scatter":
        if len(y_columns) == 1:
            ax.scatter(x_data, df[y_columns[0]], alpha=0.6, s=50)
        else:
            # 多列散点图
            for y_col in y_columns:
                ax.scatter(x_data, df[y_col], alpha=0.6, s=50, label=y_col)
            ax.legend()
        
    elif chart_type == "histogram":
        for y_col in y_columns:
            ax.hist(df[y_col], bins=30, alpha=0.6, label=y_col)
        ax.legend()
        
    elif chart_type == "pie":
        # 饼图需要特殊处理：1个分类列 + 1个数值列
        categorical_cols = df.select_dtypes(include=['object', 'string']).columns.tolist()
        if x_column in categorical_cols:
            categorical_cols.remove(x_column)
        
        # 优先使用常见的分类列（如 src_isp）作为标签
        label_column = None
        if 'src_isp' in categorical_cols:
            label_column = 'src_isp'
        elif categorical_cols:
            label_column = categorical_cols[0]
        elif x_column:
            label_column = x_column
        
        # 确定标签和数值
        if label_column and len(y_columns) == 1:
            labels_raw = df[label_column].astype(str).tolist()
            values = df[y_columns[0]].tolist()
            
            # 转换运营商名称为中文
            labels = []
            for label in labels_raw:
                # 如果是运营商名称，转换为中文
                if label.lower() in ISP_NAME_MAPPING:
                    labels.append(ISP_NAME_MAPPING[label.lower()])
                else:
                    labels.append(label)
        elif x_column and len(y_columns) == 1:
            # 如果没有分类列，使用x_column作为标签
            labels_raw = df[x_column].astype(str).tolist()
            values = df[y_columns[0]].tolist()
            
            # 转换运营商名称为中文
            labels = []
            for label in labels_raw:
                if label.lower() in ISP_NAME_MAPPING:
                    labels.append(ISP_NAME_MAPPING[label.lower()])
                else:
                    labels.append(label)
        else:
            # 如果有多列数值，使用第一列
            if x_column:
                labels_raw = df[x_column].astype(str).tolist()
                labels = []
                for label in labels_raw:
                    if label.lower() in ISP_NAME_MAPPING:
                        labels.append(ISP_NAME_MAPPING[label.lower()])
                    else:
                        labels.append(label)
            else:
                labels = [f"项目{i+1}" for i in range(len(df))]
            values = df[y_columns[0]].tolist()
        
        # 绘制饼图，使用更好的标签显示
        wedges, texts, autotexts = ax.pie(
            values, 
            labels=labels, 
            autopct='%1.1f%%', 
            startangle=90,
            textprops={'fontsize': 10}
        )
        
        # 优化标签显示：如果标签太长，可以调整
        for text in texts:
            text.set_fontsize(10)
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontweight('bold')
            autotext.set_fontsize(9)
        
        ax.axis('equal')  # 确保饼图是圆形
        
    else:
        raise ValueError(f"不支持的图表类型: {chart_type}")
    
    # 设置标签和标题
    if xlabel:
        ax.set_xlabel(xlabel)
    else:
        ax.set_xlabel(x_column)
    
    if ylabel:
        ax.set_ylabel(ylabel)
    else:
        if len(y_columns) == 1:
            ax.set_ylabel(y_columns[0])
        else:
            ax.set_ylabel("数值")
    
    if title:
        ax.set_title(title, fontsize=14, fontweight='bold')
    
    # 格式化时间轴（饼图不需要）
    if chart_type != "pie" and (x_column in ['timestamp'] or 'time' in x_column.lower()):
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M'))
        plt.xticks(rotation=45, ha='right')
    
    plt.tight_layout()
    
    # 保存文件
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"chart_{timestamp}.png"
    filepath = os.path.join(settings.STATIC_DIR, filename)
    
    plt.savefig(filepath, dpi=150, bbox_inches='tight')
    plt.close()
    
    return f"/static/{filename}"


# 图表类型同义词映射表
CHART_TYPE_SYNONYMS: Dict[str, List[str]] = {
    "pie": ["饼图", "圆形图", "扇形图", "占比图", "比例图", "pie", "pie chart", "圆形", "扇形"],
    "bar": ["柱状图", "条形图", "柱形图", "对比图", "bar", "bar chart", "柱状", "条形"],
    "line": ["折线图", "趋势图", "曲线图", "line", "line chart", "折线", "趋势", "曲线"],
    "scatter": ["散点图", "分布图", "scatter", "scatter chart", "散点"],
    "histogram": ["直方图", "频数图", "histogram", "直方", "频数"]
}


def detect_chart_type_from_query(user_query: str) -> Optional[str]:
    """
    从用户查询中检测图表类型
    
    Args:
        user_query: 用户查询字符串
        
    Returns:
        检测到的图表类型，如果未检测到则返回 None
    """
    if not user_query:
        return None
    
    user_query_lower = user_query.lower()
    
    # 遍历同义词映射表，查找匹配
    for chart_type, synonyms in CHART_TYPE_SYNONYMS.items():
        for synonym in synonyms:
            if synonym.lower() in user_query_lower:
                return chart_type
    
    return None


def auto_select_chart_type(df: pd.DataFrame, query_plan: Optional[Dict[str, Any]] = None) -> str:
    """
    根据数据特征自动选择图表类型
    
    规则：
    1. 单列分类 + 单列数值 → pie 或 bar（根据数值列名称判断）
    2. 有时间列 → line
    3. 多列数值 → line（数据点多）或 bar（数据点少）
    4. 默认 → bar
    
    Args:
        df: 数据 DataFrame
        query_plan: 查询计划（可选）
        
    Returns:
        推荐的图表类型
    """
    if df.empty:
        return "bar"  # 默认返回柱状图
    
    # 分析数据特征
    categorical_cols = df.select_dtypes(include=['object', 'string']).columns.tolist()
    numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
    time_cols = ['timestamp', 'time', 'date', 'datetime']
    has_time_col = any(col in df.columns for col in time_cols)
    
    # 规则1: 有时间列 → 折线图
    if has_time_col:
        return "line"
    
    # 规则2: 单列分类 + 单列数值 → 饼图或柱状图
    if len(categorical_cols) == 1 and len(numeric_cols) == 1:
        # 如果数值列是计数或占比相关 → 饼图
        numeric_col_name = numeric_cols[0].lower()
        if any(keyword in numeric_col_name for keyword in ['count', 'device_count', '占比', '比例', 'percent', 'percentage']):
            return "pie"
        # 否则 → 柱状图
        return "bar"
    
    # 规则3: 多列数值数据 → 根据数据点数量选择
    if len(numeric_cols) > 1:
        return "line" if len(df) > 10 else "bar"
    
    # 规则4: 单列数值 → 柱状图
    if len(numeric_cols) == 1:
        return "bar"
    
    # 规则5: 默认柱状图
    return "bar"


def recommend_chart_type(
    df: pd.DataFrame,
    user_query: Optional[str] = None,
    query_plan: Optional[Dict[str, Any]] = None
) -> str:
    """
    智能推荐图表类型（三层决策）
    
    优先级：
    1. 用户明确指定（从query_plan或user_query中提取）
    2. 基于数据特征自动选择
    
    Args:
        df: 数据 DataFrame
        user_query: 用户查询字符串（可选）
        query_plan: 查询计划（可选）
        
    Returns:
        推荐的图表类型
    """
    # 优先级1: 从 query_plan 中获取
    if query_plan and query_plan.get("chart_type"):
        chart_type = query_plan["chart_type"]
        # 如果是 "auto" 或 None，继续后续判断
        if chart_type and chart_type != "auto":
            return chart_type
    
    # 优先级2: 从 user_query 中检测
    if user_query:
        detected_type = detect_chart_type_from_query(user_query)
        if detected_type:
            return detected_type
    
    # 优先级3: 基于数据特征自动选择
    return auto_select_chart_type(df, query_plan)

