from flask import Flask, render_template, request, redirect, url_for, flash
import pymysql
import pymysql.cursors
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

app = Flask(__name__)
app.secret_key = 'your_secret_key'  # 设置会话密钥

# 数据库连接配置
DB_CONFIG = {
    'host': os.getenv('DB_HOST'),
    'user': os.getenv('DB_USER'),
    'password': os.getenv('DB_PASSWORD'),
    'db': os.getenv('DB_NAME'),
    'cursorclass': pymysql.cursors.DictCursor
}

# 初始化数据库
def init_db():
    try:
        # 先连接到MySQL服务器（不指定数据库）
        conn = pymysql.connect(
            host=DB_CONFIG['host'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            cursorclass=pymysql.cursors.DictCursor
        )
        cursor = conn.cursor()
        
        # 创建数据库
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['db']}")
        conn.commit()
        conn.close()
        
        # 连接到指定数据库
        conn = pymysql.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # 创建岗位表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS job_positions (
                id INT AUTO_INCREMENT PRIMARY KEY,   
                company_name VARCHAR(100) NOT NULL,
                position_name VARCHAR(100) NOT NULL,
                salary VARCHAR(50),
                requirements TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"数据库初始化错误: {e}")

# 获取数据库连接
def get_db_connection():
    return pymysql.connect(**DB_CONFIG)

# 主页 - 岗位列表
@app.route('/')
def index():
    # 获取筛选参数
    company_name = request.args.get('company_name', '')
    position_name = request.args.get('position_name', '')
    salary_min = request.args.get('salary_min', '')
    salary_max = request.args.get('salary_max', '')
    sort_by = request.args.get('sort_by', 'created_at')  # 排序字段
    sort_order = request.args.get('sort_order', 'desc')  # 排序顺序
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 构建查询语句
        query = "SELECT * FROM job_positions WHERE 1=1"
        params = []
        
        if company_name:
            query += " AND company_name LIKE %s"
            params.append(f"%{company_name}%")
        
        if position_name:
            query += " AND position_name LIKE %s"
            params.append(f"%{position_name}%")
        
        # 薪资范围搜索
        if salary_min:
            try:
                # 尝试提取数字部分进行比较
                min_value = float(''.join(filter(str.isdigit, salary_min)))
                query += " AND (salary LIKE %s OR salary LIKE %s OR salary LIKE %s)"
                params.extend([f"%{min_value}%", f"%{int(min_value)}%", f"{min_value}%"])
            except:
                pass  # 如果转换失败，忽略此筛选条件
        
        if salary_max:
            try:
                # 尝试提取数字部分进行比较
                max_value = float(''.join(filter(str.isdigit, salary_max)))
                query += " AND (salary LIKE %s OR salary LIKE %s OR salary LIKE %s)"
                params.extend([f"%{max_value}%", f"%{int(max_value)}%", f"%{max_value}"])
            except:
                pass  # 如果转换失败，忽略此筛选条件
        
        # 添加排序
        valid_sort_fields = ['created_at', 'company_name', 'position_name']
        if sort_by not in valid_sort_fields:
            sort_by = 'created_at'
        
        valid_sort_orders = ['asc', 'desc']
        if sort_order not in valid_sort_orders:
            sort_order = 'desc'
        
        query += f" ORDER BY {sort_by} {sort_order}"
        
        cursor.execute(query, params)
        jobs = cursor.fetchall()
        conn.close()
        
        return render_template(
            'index.html', 
            jobs=jobs, 
            company_name=company_name, 
            position_name=position_name,
            salary_min=salary_min,
            salary_max=salary_max,
            sort_by=sort_by,
            sort_order=sort_order
        )
    except Exception as e:
        flash(f"获取岗位列表失败: {e}")
        return render_template('index.html', jobs=[])

# 添加岗位
@app.route('/add', methods=['GET', 'POST'])
def add_job():
    if request.method == 'POST':
        try:
            company_name = request.form['company_name']
            position_name = request.form['position_name']
            salary = request.form['salary']
            requirements = request.form['requirements']
            
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO job_positions (company_name, position_name, salary, requirements) VALUES (%s, %s, %s, %s)",
                (company_name, position_name, salary, requirements)
            )
            conn.commit()
            conn.close()
            
            flash('岗位添加成功！')
            return redirect(url_for('index'))
        except Exception as e:
            flash(f"添加岗位失败: {e}")
    
    return render_template('add_job.html')

# 编辑岗位
@app.route('/edit/<int:job_id>', methods=['GET', 'POST'])
def edit_job(job_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if request.method == 'POST':
            company_name = request.form['company_name']
            position_name = request.form['position_name']
            salary = request.form['salary']
            requirements = request.form['requirements']
            
            cursor.execute(
                "UPDATE job_positions SET company_name=%s, position_name=%s, salary=%s, requirements=%s WHERE id=%s",
                (company_name, position_name, salary, requirements, job_id)
            )
            conn.commit()
            conn.close()
            
            flash('岗位更新成功！')
            return redirect(url_for('index'))
        else:
            cursor.execute("SELECT * FROM job_positions WHERE id=%s", (job_id,))
            job = cursor.fetchone()
            conn.close()
            
            if job:
                return render_template('edit_job.html', job=job)
            else:
                flash('岗位不存在！')
                return redirect(url_for('index'))
    except Exception as e:
        flash(f"操作失败: {e}")
        return redirect(url_for('index'))

# 删除岗位
@app.route('/delete/<int:job_id>')
def delete_job(job_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM job_positions WHERE id=%s", (job_id,))
        conn.commit()
        conn.close()
        
        flash('岗位删除成功！')
    except Exception as e:
        flash(f"删除岗位失败: {e}")
    
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_db()  # 初始化数据库
    app.run(debug=True)