# 快速启动指南

## 🚀 一键启动（Windows）

### 方法一：双击启动脚本

1. **双击 `start.bat` 文件**
2. 等待自动安装依赖（首次运行）
3. 看到以下提示表示启动成功：
   ```
   🚀 刑事辩护工作站 - 后端服务启动中...
   📌 API 地址：http://localhost:8000
   ```
4. **打开浏览器访问**：`frontend/index.html`（双击打开）

---

## 📝 手动启动（所有平台）

### 第一步：安装依赖

```bash
pip install -r requirements.txt
```

### 第二步：启动后端

**Windows**:
```bash
cd backend
python app.py
```

**Mac/Linux**:
```bash
cd backend
python3 app.py
```

### 第三步：打开前端页面

**方法一**：直接双击 `frontend/index.html`

**方法二**：使用浏览器访问文件：
```
在浏览器地址栏输入：
file:///C:/Users/橘子汽水/ClaudeCode/xingshilvshigongju/criminal-defense-workspace/frontend/index.html
```

---

## ✅ 验证安装成功

### 1. 检查后端
访问：http://localhost:8000

看到以下内容表示成功：
```json
{
  "message": "刑事辩护工作站 API",
  "version": "1.0.0",
  "author": "王吉成律师团队"
}
```

### 2. 检查前端
在浏览器中打开 `frontend/index.html`，应该看到：
- 蓝色顶部导航栏
- "盗窃罪量刑计算器"表单
- 输入框和复选框可以正常点击

### 3. 测试计算功能
1. 输入涉案金额：**15000**
2. 勾选：**自首** + **认罪认罚**
3. 点击"计算量刑"按钮
4. 应该看到右侧显示计算结果

---

## ❗ 常见问题

### 问题1：双击 start.bat 一闪而过

**原因**：Python 未安装或未加入环境变量

**解决**：
1. 检查是否已安装 Python：打开命令行输入 `python --version`
2. 如果未安装，访问：https://www.python.org/downloads/
3. 安装时勾选 "Add Python to PATH"

### 问题2：提示"依赖包未安装"

**解决**：手动安装依赖
```bash
pip install fastapi uvicorn pandas openpyxl python-docx pydantic python-multipart
```

### 问题3：前端点击计算按钮无反应

**原因**：后端未启动或端口被占用

**解决**：
1. 确认后端已启动（查看是否有 "Uvicorn running on" 字样）
2. 检查 8000 端口是否被占用：
   ```bash
   # Windows
   netstat -ano | findstr :8000

   # Mac/Linux
   lsof -i :8000
   ```
3. 如果被占用，关闭占用程序或修改 `backend/app.py` 中的端口号

### 问题4：计算结果不准确

**说明**：
- 计算结果仅供参考，基于标准量刑规则
- 实际量刑由法院根据案情决定
- 如需专业法律意见，请联系：183-0796-5661（王吉成律师）

---

## 📞 技术支持

如有问题，请联系：
- **王吉成律师**：183-0796-5661
- **微信号**：lawyer_wang_zz
- **AI法律助手**：微信小程序搜索"庐陵吉成法答"

---

## 📂 项目文件说明

```
criminal-defense-workspace/
├── start.bat              # 一键启动脚本（Windows）
├── requirements.txt       # Python 依赖列表
├── README.md             # 完整说明文档
├── QUICKSTART.md         # 本文件（快速启动指南）
├── backend/
│   └── app.py            # 后端主程序（双击或命令行启动）
└── frontend/
    └── index.html        # 前端页面（浏览器打开）
```

---

**祝您使用愉快！⚖️**
