import sqlite3
import os
from datetime import datetime


class Database:
    def __init__(self, db_name='account.db'):
        """初始化数据库连接"""
        self.db_name = db_name
        self.conn = None
        self.cursor = None
        self.connect()
        self.create_tables()
        self.migrate_database()
        self.init_default_categories()
    
    def migrate_database(self):
        """迁移旧数据库结构"""
        try:
            self.cursor.execute('PRAGMA table_info(transactions)')
            columns = [col[1] for col in self.cursor.fetchall()]
            
            if 'category_id' not in columns:
                self.cursor.execute('ALTER TABLE transactions ADD COLUMN category_id INTEGER')
                self.conn.commit()
                print("数据库迁移完成：添加了 category_id 列")
        except Exception as e:
            print(f"数据库迁移时出错: {e}")
    
    def connect(self):
        """连接到数据库"""
        self.conn = sqlite3.connect(self.db_name)
        self.cursor = self.conn.cursor()
    
    def create_tables(self):
        """创建所有数据表"""
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT NOT NULL,
                is_default INTEGER DEFAULT 0
            )
        ''')
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                category_id INTEGER,
                amount REAL NOT NULL,
                remark TEXT,
                date TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id) REFERENCES categories (id)
            )
        ''')
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                month TEXT NOT NULL,
                amount REAL NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS deleted_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_id INTEGER NOT NULL,
                type TEXT NOT NULL,
                category_id INTEGER,
                amount REAL NOT NULL,
                remark TEXT,
                date TEXT,
                deleted_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        self.conn.commit()
    
    def init_default_categories(self):
        """初始化默认分类"""
        self.cursor.execute('SELECT COUNT(*) FROM categories')
        if self.cursor.fetchone()[0] == 0:
            default_categories = [
                ('工资', 'income', 1),
                ('奖金', 'income', 1),
                ('投资收益', 'income', 1),
                ('其他收入', 'income', 1),
                ('餐饮', 'expense', 1),
                ('交通', 'expense', 1),
                ('购物', 'expense', 1),
                ('娱乐', 'expense', 1),
                ('医疗', 'expense', 1),
                ('教育', 'expense', 1),
                ('住房', 'expense', 1),
                ('其他支出', 'expense', 1),
            ]
            
            self.cursor.executemany(
                'INSERT INTO categories (name, type, is_default) VALUES (?, ?, ?)',
                default_categories
            )
            self.conn.commit()
    
    def get_categories(self, trans_type=None):
        """获取分类列表
        
        Args:
            trans_type (str): 可选，'income' 或 'expense'，用于筛选分类类型
        
        Returns:
            list: 分类列表
        """
        if trans_type:
            self.cursor.execute(
                'SELECT id, name, type FROM categories WHERE type = ? ORDER BY id',
                (trans_type,)
            )
        else:
            self.cursor.execute(
                'SELECT id, name, type FROM categories ORDER BY type, id'
            )
        return self.cursor.fetchall()
    
    def add_transaction(self, trans_type, category_id, amount, remark=''):
        """添加一条收支记录
        
        Args:
            trans_type (str): 交易类型，'income' 或 'expense'
            category_id (int): 分类ID
            amount (float): 金额
            remark (str): 备注，默认为空字符串
        
        Returns:
            bool: 是否成功添加
        """
        try:
            self.cursor.execute(
                'INSERT INTO transactions (type, category_id, amount, remark) VALUES (?, ?, ?, ?)',
                (trans_type, category_id, amount, remark)
            )
            self.conn.commit()
            return True
        except Exception as e:
            print(f"添加记录失败: {e}")
            return False
    
    def update_transaction(self, trans_id, trans_type, category_id, amount, remark=''):
        """更新一条收支记录
        
        Args:
            trans_id (int): 记录ID
            trans_type (str): 交易类型
            category_id (int): 分类ID
            amount (float): 金额
            remark (str): 备注
        
        Returns:
            bool: 是否成功更新
        """
        try:
            self.cursor.execute(
                '''UPDATE transactions 
                   SET type = ?, category_id = ?, amount = ?, remark = ?
                   WHERE id = ?''',
                (trans_type, category_id, amount, remark, trans_id)
            )
            self.conn.commit()
            return True
        except Exception as e:
            print(f"更新记录失败: {e}")
            return False
    
    def delete_transaction(self, trans_id):
        """删除一条收支记录（软删除，备份到删除表）
        
        Args:
            trans_id (int): 记录ID
        
        Returns:
            bool: 是否成功删除
        """
        try:
            self.cursor.execute(
                'SELECT id, type, category_id, amount, remark, date FROM transactions WHERE id = ?',
                (trans_id,)
            )
            record = self.cursor.fetchone()
            
            if record:
                self.cursor.execute(
                    '''INSERT INTO deleted_transactions 
                       (original_id, type, category_id, amount, remark, date)
                       VALUES (?, ?, ?, ?, ?, ?)''',
                    record
                )
                
                self.cursor.execute('DELETE FROM transactions WHERE id = ?', (trans_id,))
                self.conn.commit()
                return True
            return False
        except Exception as e:
            print(f"删除记录失败: {e}")
            return False
    
    def get_transaction_by_id(self, trans_id):
        """根据ID获取交易记录
        
        Args:
            trans_id (int): 记录ID
        
        Returns:
            tuple: 交易记录
        """
        self.cursor.execute(
            '''SELECT t.id, t.type, t.category_id, c.name as category_name, 
                      t.amount, t.remark, t.date
               FROM transactions t
               LEFT JOIN categories c ON t.category_id = c.id
               WHERE t.id = ?''',
            (trans_id,)
        )
        return self.cursor.fetchone()
    
    def get_all_transactions(self, start_date=None, end_date=None, trans_type=None):
        """获取交易记录（支持筛选）
        
        Args:
            start_date (str): 开始日期，格式 'YYYY-MM-DD'
            end_date (str): 结束日期，格式 'YYYY-MM-DD'
            trans_type (str): 交易类型，'income' 或 'expense'
        
        Returns:
            list: 交易记录列表
        """
        query = '''
            SELECT t.id, t.type, c.name as category_name, t.amount, t.remark, t.date
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE 1=1
        '''
        params = []
        
        if start_date:
            query += ' AND date(t.date) >= ?'
            params.append(start_date)
        
        if end_date:
            query += ' AND date(t.date) <= ?'
            params.append(end_date)
        
        if trans_type:
            query += ' AND t.type = ?'
            params.append(trans_type)
        
        query += ' ORDER BY t.date DESC'
        
        self.cursor.execute(query, params)
        return self.cursor.fetchall()
    
    def get_summary(self, start_date=None, end_date=None):
        """获取收支汇总（支持日期筛选）
        
        Args:
            start_date (str): 开始日期
            end_date (str): 结束日期
        
        Returns:
            dict: 包含总收入、总支出和结余的字典
        """
        base_query = 'SELECT SUM(amount) FROM transactions WHERE type = ?'
        params_income = ['income']
        params_expense = ['expense']
        
        if start_date:
            base_query += ' AND date(date) >= ?'
            params_income.append(start_date)
            params_expense.append(start_date)
        
        if end_date:
            base_query += ' AND date(date) <= ?'
            params_income.append(end_date)
            params_expense.append(end_date)
        
        self.cursor.execute(base_query, params_income)
        total_income = self.cursor.fetchone()[0] or 0.0
        
        self.cursor.execute(base_query, params_expense)
        total_expense = self.cursor.fetchone()[0] or 0.0
        
        balance = total_income - total_expense
        
        return {
            'total_income': total_income,
            'total_expense': total_expense,
            'balance': balance
        }
    
    def set_budget(self, month, amount):
        """设置月度预算
        
        Args:
            month (str): 月份，格式 'YYYY-MM'
            amount (float): 预算金额
        
        Returns:
            bool: 是否成功设置
        """
        try:
            self.cursor.execute(
                'SELECT id FROM budgets WHERE month = ?',
                (month,)
            )
            existing = self.cursor.fetchone()
            
            if existing:
                self.cursor.execute(
                    'UPDATE budgets SET amount = ? WHERE month = ?',
                    (amount, month)
                )
            else:
                self.cursor.execute(
                    'INSERT INTO budgets (month, amount) VALUES (?, ?)',
                    (month, amount)
                )
            
            self.conn.commit()
            return True
        except Exception as e:
            print(f"设置预算失败: {e}")
            return False
    
    def get_budget(self, month):
        """获取月度预算
        
        Args:
            month (str): 月份，格式 'YYYY-MM'
        
        Returns:
            float: 预算金额，如果没有设置则返回None
        """
        self.cursor.execute(
            'SELECT amount FROM budgets WHERE month = ?',
            (month,)
        )
        result = self.cursor.fetchone()
        return result[0] if result else None
    
    def get_monthly_expense(self, month):
        """获取月度支出总额
        
        Args:
            month (str): 月份，格式 'YYYY-MM'
        
        Returns:
            float: 月度支出总额
        """
        self.cursor.execute(
            '''SELECT SUM(amount) FROM transactions 
               WHERE type = 'expense' AND strftime('%Y-%m', date) = ?''',
            (month,)
        )
        result = self.cursor.fetchone()
        return result[0] or 0.0
    
    def check_budget_exceeded(self, month):
        """检查月度预算是否超额
        
        Args:
            month (str): 月份，格式 'YYYY-MM'
        
        Returns:
            dict: 包含预算信息和是否超额的字典
        """
        budget = self.get_budget(month)
        if budget is None:
            return {
                'budget_set': False,
                'budget': 0,
                'expense': 0,
                'remaining': 0,
                'exceeded': False
            }
        
        expense = self.get_monthly_expense(month)
        remaining = budget - expense
        
        return {
            'budget_set': True,
            'budget': budget,
            'expense': expense,
            'remaining': remaining,
            'exceeded': remaining < 0
        }
    
    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
