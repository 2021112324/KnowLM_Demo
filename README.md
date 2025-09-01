# KnowLM 知识图谱抽取系统

KnowLM 是一个基于langextract的知识图谱抽取系统，可以从各类文档中自动提取实体、属性和关系信息，构建知识图谱并存储到Neo4j图数据库中。

## 项目简介

该系统主要用于从非结构化文本中提取结构化知识，构建知识图谱。目前仅支持txt的上传和处理，通过大语言模型进行知识抽取，最终将结果以图谱形式存储在Neo4j数据库中。

## 功能特性

- 基于langextract模型的知识抽取
- 可视化知识图谱展示
- 多层级知识管理（文档级、领域级、全局级）
- 标签化数据隔离
- 知识图谱数据验证和清理

## 技术架构

- 后端：FastAPI + Python
- 前端：HTML + JavaScript + Cytoscape.js
- 大语言模型：通义千问（Qwen）
- 数据库：Neo4j图数据库
- 依赖管理：requirements.txt

## 目录结构
```
KnowLM_Demo/ 
├── app/ # 应用核心代码 
│ ├── api/ # API接口 
│ ├── models/ # 数据模型 
│ ├── service/ # 业务服务 
│ ├── utils/ # 控件（包含改造的langextract库）
│ └── test/ # 测试文件 
├── static/ # 静态资源文件 
├── uploads/ # 上传文件目录 
├── main.py # 应用入口 
├── requirements.txt # 依赖包列表 
└── README.md # 项目说明文档
```

## 环境依赖

- Python 3.8+
- Neo4j数据库
- 通义千问API访问权限

## 安装部署

1. 克隆项目代码：
```bash 
git clone git@github.com:2021112324/KnowLM_Demo.git
cd KnowLM_Demo
```
2. 安装依赖：
```bash 
pip install -r requirements.txt
```
3. 配置环境变量(默认配置为60.205.171.106:7687)：
在项目根目录创建 `.env` 文件，配置Neo4j数据库连接信息：
```env 
NEO4J_URI=bolt://60.205.171.106:7687 
NEO4J_USERNAME=neo4j 
NEO4J_PASSWORD=hit-wE8sR9wQ3pG1 
NEO4J_DATABASE=neo4j
```
4. 启动服务：
```bash
python main.py
```
5. 访问应用：
打开浏览器访问 `http://localhost:8000`

## 使用说明

1. 打开系统首页，选择需要处理的文档文件
2. 填写提示词（Prompt），定义需要抽取的实体类型和关系类型
3. 设置图谱标签和存储层级
4. 点击"抽取知识图谱"按钮开始处理
5. 在结果区域查看抽取的知识图谱可视化展示
6. 系统会自动将结果保存到Neo4j数据库中

## API接口

- `POST /api/extract_kg` - 抽取知识图谱
- `POST /api/clear_kg` - 清空当前标签数据
- `POST /api/clear_all_kg` - 清空所有数据
- `GET /api/health` - 健康检查

## 核心组件

### 知识抽取服务
使用大语言模型从文本中抽取实体和关系，支持自定义提示词和示例数据。

### 数据存储
使用Neo4j图数据库存储知识图谱，支持标签化数据隔离和多层级管理。

### 可视化展示
基于Cytoscape.js实现知识图谱的可视化展示。

## 注意事项

1. 确保Neo4j数据库服务正常运行
2. 需要有效的通义千问API密钥
3. 处理大文件时可能需要较长时间
4. 系统提供数据清理功能，请谨慎使用清空所有数据功能
