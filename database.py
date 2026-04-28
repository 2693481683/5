import sqlite3
import os


class Database:
    def __init__(self, db_name='account.db'):
        """初始化数据库连接"""
        self.db_name = db_name
        self.conn = None
        self.cursor = None
        self.connect()
        self.create_table()
    
    def connect(self):
        """连接到数据库"""
        self.conn = sqlite3.connect(self.db_name)
        self.cursor = self.conn.cursor()
    
    def create_table(self):
        """创建记录表"""
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                amount REAL NOT NULL,
                remark TEXT,
                date TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        self.conn.commit()
    
    def add_transaction(self, trans_type, amount, remark=''):
        """添加一条收支记录
        
        Args:
            trans_type (str): 交易类型，'income' 或 'expense'
            amount (float): 金额
            remark (str): 备注，默认为空字符串
        
        Returns:
            bool: 是否成功添加
        """
        try:
            self.cursor.execute(
                'INSERT INTO transactions (type, amount, remark) VALUES (?, ?, ?)',
                (trans_type, amount, remark)
            )
            self.conn.commit()
            return True
        except Exception as e:
            print(f"添加记录失败: {e}")
            return False
    
    def get_all_transactions(self):
        """获取所有交易记录
        
        Returns:
            list: 所有交易记录的列表，每条记录是一个元组
        """
        self.cursor.execute(
            'SELECT id, type, amount, remark, date FROM transactions ORDER BY date DESC'
        )
        return self.cursor.fetchall()
    
    def get_summary(self):
        """获取收支汇总
        
        Returns:
            dict: 包含总收入、总支出和结余的字典
        """
        self.cursor.execute(
            "SELECT SUM(amount) FROM transactions WHERE type = 'income'"
        )
        total_income = self.cursor.fetchone()[0] or 0.0
        
        self.cursor.execute(
            "SELECT SUM(amount) FROM transactions WHERE type = 'expense'"
        )
        total_expense = self.cursor.fetchone()[0] or 0.0
        
        balance = total_income - total_expense
        
        return {
            'total_income': total_income,
            'total_expense': total_expense,
            'balance': balance
        }
    
    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
