import tkinter as tk
from tkinter import ttk, messagebox
from database import Database


class AccountingSystem:
    def __init__(self, root):
        """初始化记账系统界面"""
        self.root = root
        self.root.title("简易个人记账系统")
        self.root.geometry("700x500")
        self.root.resizable(False, False)
        
        # 初始化数据库
        self.db = Database()
        
        # 创建界面
        self.create_widgets()
        
        # 加载初始数据
        self.load_transactions()
        self.update_summary()
    
    def create_widgets(self):
        """创建所有界面组件"""
        # 标题
        title_label = tk.Label(
            self.root, 
            text="简易个人记账系统", 
            font=("Arial", 18, "bold")
        )
        title_label.pack(pady=10)
        
        # 输入区域框架
        input_frame = tk.LabelFrame(self.root, text="收支录入", padx=10, pady=10)
        input_frame.pack(pady=10, padx=20, fill="x")
        
        # 类型选择
        type_label = tk.Label(input_frame, text="类型:")
        type_label.grid(row=0, column=0, padx=5, pady=5)
        
        self.trans_type = tk.StringVar(value="income")
        income_radio = tk.Radiobutton(
            input_frame, text="收入", variable=self.trans_type, value="income"
        )
        income_radio.grid(row=0, column=1, padx=5, pady=5)
        
        expense_radio = tk.Radiobutton(
            input_frame, text="支出", variable=self.trans_type, value="expense"
        )
        expense_radio.grid(row=0, column=2, padx=5, pady=5)
        
        # 金额输入
        amount_label = tk.Label(input_frame, text="金额:")
        amount_label.grid(row=0, column=3, padx=5, pady=5)
        
        self.amount_entry = tk.Entry(input_frame, width=15)
        self.amount_entry.grid(row=0, column=4, padx=5, pady=5)
        
        # 备注输入
        remark_label = tk.Label(input_frame, text="备注:")
        remark_label.grid(row=0, column=5, padx=5, pady=5)
        
        self.remark_entry = tk.Entry(input_frame, width=20)
        self.remark_entry.grid(row=0, column=6, padx=5, pady=5)
        
        # 添加按钮
        add_button = tk.Button(
            input_frame, text="添加记录", command=self.add_transaction, bg="#4CAF50", fg="white"
        )
        add_button.grid(row=0, column=7, padx=10, pady=5)
        
        # 明细查看区域
        detail_frame = tk.LabelFrame(self.root, text="收支明细", padx=10, pady=10)
        detail_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        # 创建表格
        columns = ("id", "type", "amount", "remark", "date")
        self.tree = ttk.Treeview(
            detail_frame, columns=columns, show="headings", height=10
        )
        
        # 设置列标题
        self.tree.heading("id", text="序号")
        self.tree.heading("type", text="类型")
        self.tree.heading("amount", text="金额")
        self.tree.heading("remark", text="备注")
        self.tree.heading("date", text="日期时间")
        
        # 设置列宽
        self.tree.column("id", width=50, anchor="center")
        self.tree.column("type", width=80, anchor="center")
        self.tree.column("amount", width=100, anchor="center")
        self.tree.column("remark", width=200, anchor="w")
        self.tree.column("date", width=180, anchor="center")
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(detail_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # 汇总区域
        summary_frame = tk.LabelFrame(self.root, text="收支汇总", padx=10, pady=10)
        summary_frame.pack(pady=10, padx=20, fill="x")
        
        # 总收入
        self.income_label = tk.Label(
            summary_frame, text="总收入: ￥0.00", font=("Arial", 12), fg="green"
        )
        self.income_label.pack(side="left", padx=20)
        
        # 总支出
        self.expense_label = tk.Label(
            summary_frame, text="总支出: ￥0.00", font=("Arial", 12), fg="red"
        )
        self.expense_label.pack(side="left", padx=20)
        
        # 结余
        self.balance_label = tk.Label(
            summary_frame, text="结余: ￥0.00", font=("Arial", 12), fg="blue"
        )
        self.balance_label.pack(side="left", padx=20)
        
        # 刷新按钮
        refresh_button = tk.Button(
            summary_frame, text="刷新", command=self.refresh_data, bg="#2196F3", fg="white"
        )
        refresh_button.pack(side="right", padx=10)
    
    def add_transaction(self):
        """添加收支记录"""
        # 获取输入值
        trans_type = self.trans_type.get()
        amount_str = self.amount_entry.get().strip()
        remark = self.remark_entry.get().strip()
        
        # 验证输入
        if not amount_str:
            messagebox.showerror("错误", "请输入金额！")
            return
        
        try:
            amount = float(amount_str)
            if amount <= 0:
                raise ValueError("金额必须大于0")
        except ValueError:
            messagebox.showerror("错误", "请输入有效的金额（大于0的数字）！")
            return
        
        # 添加到数据库
        if self.db.add_transaction(trans_type, amount, remark):
            messagebox.showinfo("成功", "记录添加成功！")
            # 清空输入框
            self.amount_entry.delete(0, tk.END)
            self.remark_entry.delete(0, tk.END)
            # 刷新数据
            self.refresh_data()
        else:
            messagebox.showerror("错误", "记录添加失败！")
    
    def load_transactions(self):
        """加载所有交易记录到表格"""
        # 清空表格
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 获取所有记录
        transactions = self.db.get_all_transactions()
        
        # 添加到表格
        for trans in transactions:
            trans_id, trans_type, amount, remark, date = trans
            # 转换类型显示
            type_display = "收入" if trans_type == "income" else "支出"
            # 格式化金额
            amount_display = f"￥{amount:.2f}"
            # 插入表格
            self.tree.insert(
                "", "end", 
                values=(trans_id, type_display, amount_display, remark, date)
            )
    
    def update_summary(self):
        """更新收支汇总信息"""
        summary = self.db.get_summary()
        
        total_income = summary['total_income']
        total_expense = summary['total_expense']
        balance = summary['balance']
        
        self.income_label.config(text=f"总收入: ￥{total_income:.2f}")
        self.expense_label.config(text=f"总支出: ￥{total_expense:.2f}")
        self.balance_label.config(text=f"结余: ￥{balance:.2f}")
    
    def refresh_data(self):
        """刷新所有数据"""
        self.load_transactions()
        self.update_summary()
    
    def __del__(self):
        """析构函数，关闭数据库连接"""
        if hasattr(self, 'db'):
            self.db.close()


if __name__ == "__main__":
    root = tk.Tk()
    app = AccountingSystem(root)
    root.mainloop()
