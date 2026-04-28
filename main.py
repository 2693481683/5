import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from database import Database
from datetime import datetime
import os

try:
    import openpyxl
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False


class AccountingSystem:
    def __init__(self, root):
        """初始化记账系统界面"""
        self.root = root
        self.root.title("个人记账系统")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        self.db = Database()
        self.selected_trans_id = None
        self.edit_mode = False
        
        self.create_widgets()
        self.load_initial_data()
        self.check_budget_warning()
    
    def create_widgets(self):
        """创建所有界面组件"""
        style = ttk.Style()
        style.configure('TNotebook.Tab', padding=[10, 5], font=('Arial', 10))
        style.configure('TLabel', font=('Arial', 10))
        style.configure('TButton', font=('Arial', 10))
        style.configure('Treeview', rowheight=25)
        
        title_label = tk.Label(
            self.root, 
            text="个人记账系统", 
            font=("Arial", 20, "bold"),
            pady=10
        )
        title_label.pack()
        
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.create_record_tab()
        self.create_detail_tab()
        self.create_budget_tab()
    
    def create_record_tab(self):
        """创建收支录入标签页"""
        record_frame = ttk.Frame(self.notebook, padding=20)
        self.notebook.add(record_frame, text="  收支录入  ")
        
        input_container = ttk.LabelFrame(record_frame, text="快速记账", padding=20)
        input_container.pack(fill="x", pady=10)
        
        row1 = ttk.Frame(input_container)
        row1.pack(fill="x", pady=10)
        
        ttk.Label(row1, text="类型:", width=8).pack(side="left", padx=5)
        
        self.trans_type = tk.StringVar(value="expense")
        type_frame = ttk.Frame(row1)
        type_frame.pack(side="left", padx=5)
        
        ttk.Radiobutton(
            type_frame, text="支出", variable=self.trans_type, 
            value="expense", command=self.update_categories
        ).pack(side="left", padx=10)
        
        ttk.Radiobutton(
            type_frame, text="收入", variable=self.trans_type, 
            value="income", command=self.update_categories
        ).pack(side="left", padx=10)
        
        ttk.Label(row1, text="分类:", width=8).pack(side="left", padx=5)
        
        self.category_var = tk.StringVar()
        self.category_combo = ttk.Combobox(
            row1, textvariable=self.category_var, 
            state="readonly", width=15, font=('Arial', 10)
        )
        self.category_combo.pack(side="left", padx=5)
        
        row2 = ttk.Frame(input_container)
        row2.pack(fill="x", pady=10)
        
        ttk.Label(row2, text="金额:", width=8).pack(side="left", padx=5)
        
        self.amount_entry = ttk.Entry(row2, width=20, font=('Arial', 12))
        self.amount_entry.pack(side="left", padx=5)
        
        ttk.Label(row2, text="元", font=('Arial', 10)).pack(side="left")
        
        ttk.Label(row2, text="备注:", width=8).pack(side="left", padx=15)
        
        self.remark_entry = ttk.Entry(row2, width=30, font=('Arial', 10))
        self.remark_entry.pack(side="left", padx=5)
        
        row3 = ttk.Frame(input_container)
        row3.pack(fill="x", pady=15)
        
        btn_frame = ttk.Frame(row3)
        btn_frame.pack(anchor="center")
        
        self.add_btn = ttk.Button(
            btn_frame, text="✓ 保存记录", command=self.save_transaction,
            width=15
        )
        self.add_btn.pack(side="left", padx=10)
        
        ttk.Button(
            btn_frame, text="✗ 清空", command=self.clear_inputs,
            width=12
        ).pack(side="left", padx=10)
        
        quick_frame = ttk.LabelFrame(record_frame, text="常用支出（点击快速添加）", padding=15)
        quick_frame.pack(fill="x", pady=10)
        
        quick_expenses = [
            ("早餐", 10), ("午餐", 20), ("晚餐", 30),
            ("交通", 5), ("饮料", 8), ("零食", 15),
            ("购物", 50), ("娱乐", 30), ("其他", 0)
        ]
        
        for i, (name, amount) in enumerate(quick_expenses):
            btn = ttk.Button(
                quick_frame, text=f"{name}\n{amount if amount > 0 else '?'}元",
                command=lambda n=name, a=amount: self.quick_add(n, a),
                width=10
            )
            btn.grid(row=i//3, column=i%3, padx=10, pady=5)
        
        for i in range(3):
            quick_frame.columnconfigure(i, weight=1)
        
        self.edit_label = ttk.Label(
            record_frame, text="", foreground="blue", font=('Arial', 10)
        )
        self.edit_label.pack(pady=5)
    
    def create_detail_tab(self):
        """创建明细查看标签页"""
        detail_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(detail_frame, text="  明细查看  ")
        
        filter_frame = ttk.LabelFrame(detail_frame, text="筛选条件", padding=10)
        filter_frame.pack(fill="x", pady=5)
        
        filter_row = ttk.Frame(filter_frame)
        filter_row.pack(fill="x", pady=5)
        
        ttk.Label(filter_row, text="类型:").pack(side="left", padx=5)
        self.filter_type = tk.StringVar(value="all")
        ttk.Combobox(
            filter_row, textvariable=self.filter_type, 
            values=["全部", "收入", "支出"],
            state="readonly", width=10
        ).pack(side="left", padx=5)
        
        ttk.Label(filter_row, text="开始日期:").pack(side="left", padx=15)
        self.start_date = ttk.Entry(filter_row, width=12)
        self.start_date.pack(side="left", padx=5)
        
        ttk.Label(filter_row, text="结束日期:").pack(side="left", padx=5)
        self.end_date = ttk.Entry(filter_row, width=12)
        self.end_date.pack(side="left", padx=5)
        
        ttk.Button(
            filter_row, text="🔍 筛选", command=self.apply_filter
        ).pack(side="left", padx=15)
        
        ttk.Button(
            filter_row, text="✗ 清除筛选", command=self.clear_filter
        ).pack(side="left", padx=5)
        
        table_frame = ttk.LabelFrame(detail_frame, text="交易记录", padding=10)
        table_frame.pack(fill="both", expand=True, pady=5)
        
        columns = ("id", "type", "category", "amount", "remark", "date")
        self.tree = ttk.Treeview(
            table_frame, columns=columns, show="headings", height=15
        )
        
        self.tree.heading("id", text="序号")
        self.tree.heading("type", text="类型")
        self.tree.heading("category", text="分类")
        self.tree.heading("amount", text="金额")
        self.tree.heading("remark", text="备注")
        self.tree.heading("date", text="时间")
        
        self.tree.column("id", width=60, anchor="center")
        self.tree.column("type", width=60, anchor="center")
        self.tree.column("category", width=100, anchor="center")
        self.tree.column("amount", width=100, anchor="e")
        self.tree.column("remark", width=250, anchor="w")
        self.tree.column("date", width=160, anchor="center")
        
        scrollbar_y = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar_y.grid(row=0, column=1, sticky="ns")
        scrollbar_x.grid(row=1, column=0, sticky="ew")
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        action_frame = ttk.Frame(detail_frame)
        action_frame.pack(fill="x", pady=10)
        
        ttk.Button(
            action_frame, text="✏️ 修改选中", command=self.edit_selected
        ).pack(side="left", padx=10)
        
        ttk.Button(
            action_frame, text="🗑️ 删除选中", command=self.delete_selected
        ).pack(side="left", padx=10)
        
        ttk.Button(
            action_frame, text="📊 导出Excel", command=self.export_to_excel
        ).pack(side="left", padx=10)
        
        ttk.Button(
            action_frame, text="🔄 刷新", command=self.refresh_transactions
        ).pack(side="left", padx=10)
        
        summary_frame = ttk.LabelFrame(detail_frame, text="当前筛选汇总", padding=10)
        summary_frame.pack(fill="x", pady=5)
        
        self.summary_income = ttk.Label(
            summary_frame, text="总收入: ￥0.00", 
            foreground="green", font=('Arial', 11, 'bold')
        )
        self.summary_income.pack(side="left", padx=30)
        
        self.summary_expense = ttk.Label(
            summary_frame, text="总支出: ￥0.00", 
            foreground="red", font=('Arial', 11, 'bold')
        )
        self.summary_expense.pack(side="left", padx=30)
        
        self.summary_balance = ttk.Label(
            summary_frame, text="结余: ￥0.00", 
            foreground="blue", font=('Arial', 11, 'bold')
        )
        self.summary_balance.pack(side="left", padx=30)
    
    def create_budget_tab(self):
        """创建预算管理标签页"""
        budget_frame = ttk.Frame(self.notebook, padding=20)
        self.notebook.add(budget_frame, text="  预算管理  ")
        
        set_frame = ttk.LabelFrame(budget_frame, text="设置月度预算", padding=20)
        set_frame.pack(fill="x", pady=10)
        
        row1 = ttk.Frame(set_frame)
        row1.pack(fill="x", pady=10)
        
        current_month = datetime.now().strftime("%Y-%m")
        ttk.Label(row1, text="月份:").pack(side="left", padx=5)
        
        self.budget_month = ttk.Entry(row1, width=12)
        self.budget_month.insert(0, current_month)
        self.budget_month.pack(side="left", padx=5)
        
        ttk.Label(row1, text="预算金额:").pack(side="left", padx=20)
        
        self.budget_amount = ttk.Entry(row1, width=15)
        self.budget_amount.pack(side="left", padx=5)
        
        ttk.Label(row1, text="元").pack(side="left")
        
        ttk.Button(
            row1, text="✓ 保存预算", command=self.save_budget
        ).pack(side="left", padx=20)
        
        status_frame = ttk.LabelFrame(budget_frame, text="本月预算状态", padding=20)
        status_frame.pack(fill="x", pady=10)
        
        self.budget_status = ttk.Frame(status_frame)
        self.budget_status.pack(fill="x", pady=10)
        
        self.budget_info_labels = {}
        info_items = [
            ("预算总额", "budget", "black"),
            ("已支出", "spent", "red"),
            ("剩余", "remaining", "green"),
            ("使用比例", "percent", "blue")
        ]
        
        for i, (label, key, color) in enumerate(info_items):
            frame = ttk.Frame(self.budget_status)
            frame.grid(row=0, column=i, padx=20, pady=10)
            
            ttk.Label(frame, text=label, font=('Arial', 10)).pack()
            
            self.budget_info_labels[key] = ttk.Label(
                frame, text="--", font=('Arial', 14, 'bold'), foreground=color
            )
            self.budget_info_labels[key].pack()
        
        self.warning_label = ttk.Label(
            status_frame, text="", font=('Arial', 12, 'bold'), foreground="red"
        )
        self.warning_label.pack(pady=10)
        
        tips_frame = ttk.LabelFrame(budget_frame, text="使用提示", padding=15)
        tips_frame.pack(fill="x", pady=10)
        
        tips_text = """
        💡 使用提示：
        1. 设置月度预算后，系统会自动监控支出情况
        2. 当支出超过预算的80%时，会显示黄色警告
        3. 当支出超过预算时，会显示红色警告
        4. 每次打开软件时，系统会自动检查本月预算状态
        """
        ttk.Label(tips_frame, text=tips_text, justify="left", font=('Arial', 10)).pack()
    
    def load_initial_data(self):
        """加载初始数据"""
        self.update_categories()
        self.refresh_transactions()
        self.update_budget_status()
    
    def update_categories(self):
        """根据选中的类型更新分类下拉框"""
        trans_type = self.trans_type.get()
        categories = self.db.get_categories(trans_type)
        
        category_names = [cat[1] for cat in categories]
        self.category_combo['values'] = category_names
        
        if category_names:
            self.category_combo.current(0)
        
        self.category_id_map = {cat[1]: cat[0] for cat in categories}
    
    def quick_add(self, category_name, default_amount):
        """快速添加常用支出"""
        self.trans_type.set("expense")
        self.update_categories()
        
        if category_name in self.category_id_map:
            self.category_var.set(category_name)
        
        if default_amount > 0:
            self.amount_entry.delete(0, tk.END)
            self.amount_entry.insert(0, str(default_amount))
        else:
            self.amount_entry.delete(0, tk.END)
            self.amount_entry.focus_set()
        
        self.remark_entry.delete(0, tk.END)
    
    def save_transaction(self):
        """保存交易记录"""
        trans_type = self.trans_type.get()
        category_name = self.category_var.get()
        amount_str = self.amount_entry.get().strip()
        remark = self.remark_entry.get().strip()
        
        if not category_name:
            messagebox.showerror("错误", "请选择分类！")
            return
        
        if not amount_str:
            messagebox.showerror("错误", "请输入金额！")
            return
        
        try:
            amount = float(amount_str)
            if amount <= 0:
                raise ValueError("金额必须大于0")
        except ValueError:
            messagebox.showerror("错误", "请输入有效的金额！")
            return
        
        category_id = self.category_id_map.get(category_name)
        
        if self.edit_mode and self.selected_trans_id:
            success = self.db.update_transaction(
                self.selected_trans_id, trans_type, category_id, amount, remark
            )
            msg = "记录修改成功！"
        else:
            success = self.db.add_transaction(trans_type, category_id, amount, remark)
            msg = "记录添加成功！"
        
        if success:
            messagebox.showinfo("成功", msg)
            self.clear_inputs()
            self.refresh_transactions()
            self.update_budget_status()
            self.check_budget_warning()
        else:
            messagebox.showerror("错误", "操作失败！")
    
    def clear_inputs(self):
        """清空输入框"""
        self.amount_entry.delete(0, tk.END)
        self.remark_entry.delete(0, tk.END)
        self.edit_mode = False
        self.selected_trans_id = None
        self.edit_label.config(text="")
        self.add_btn.config(text="✓ 保存记录")
    
    def refresh_transactions(self):
        """刷新交易记录列表"""
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        transactions = self.db.get_all_transactions()
        
        for trans in transactions:
            trans_id, trans_type, category_name, amount, remark, date = trans
            type_display = "收入" if trans_type == "income" else "支出"
            amount_display = f"￥{amount:.2f}"
            
            if trans_type == "income":
                tags = ('income',)
            else:
                tags = ('expense',)
            
            self.tree.insert(
                "", "end", 
                values=(trans_id, type_display, category_name, amount_display, remark, date),
                tags=tags
            )
        
        self.tree.tag_configure('income', foreground='green')
        self.tree.tag_configure('expense', foreground='red')
        
        self.update_summary()
    
    def update_summary(self, start_date=None, end_date=None, trans_type=None):
        """更新汇总信息"""
        summary = self.db.get_summary(start_date, end_date)
        
        total_income = summary['total_income']
        total_expense = summary['total_expense']
        balance = summary['balance']
        
        self.summary_income.config(text=f"总收入: ￥{total_income:.2f}")
        self.summary_expense.config(text=f"总支出: ￥{total_expense:.2f}")
        self.summary_balance.config(text=f"结余: ￥{balance:.2f}")
    
    def apply_filter(self):
        """应用筛选条件"""
        filter_type = self.filter_type.get()
        start_date = self.start_date.get().strip()
        end_date = self.end_date.get().strip()
        
        trans_type = None
        if filter_type == "收入":
            trans_type = "income"
        elif filter_type == "支出":
            trans_type = "expense"
        
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        transactions = self.db.get_all_transactions(
            start_date if start_date else None,
            end_date if end_date else None,
            trans_type
        )
        
        for trans in transactions:
            trans_id, trans_type, category_name, amount, remark, date = trans
            type_display = "收入" if trans_type == "income" else "支出"
            amount_display = f"￥{amount:.2f}"
            
            if trans_type == "income":
                tags = ('income',)
            else:
                tags = ('expense',)
            
            self.tree.insert(
                "", "end", 
                values=(trans_id, type_display, category_name, amount_display, remark, date),
                tags=tags
            )
        
        self.tree.tag_configure('income', foreground='green')
        self.tree.tag_configure('expense', foreground='red')
        
        self.update_summary(
            start_date if start_date else None,
            end_date if end_date else None
        )
    
    def clear_filter(self):
        """清除筛选条件"""
        self.filter_type.set("all")
        self.start_date.delete(0, tk.END)
        self.end_date.delete(0, tk.END)
        self.refresh_transactions()
    
    def edit_selected(self):
        """编辑选中的记录"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择要修改的记录！")
            return
        
        item = self.tree.item(selected[0])
        values = item['values']
        trans_id = values[0]
        
        trans = self.db.get_transaction_by_id(trans_id)
        if not trans:
            messagebox.showerror("错误", "记录不存在！")
            return
        
        self.selected_trans_id = trans_id
        self.edit_mode = True
        
        trans_type = trans[1]
        category_id = trans[2]
        category_name = trans[3]
        amount = trans[4]
        remark = trans[5] or ""
        
        self.trans_type.set(trans_type)
        self.update_categories()
        self.category_var.set(category_name)
        
        self.amount_entry.delete(0, tk.END)
        self.amount_entry.insert(0, str(amount))
        
        self.remark_entry.delete(0, tk.END)
        self.remark_entry.insert(0, remark)
        
        self.edit_label.config(text=f"正在编辑记录 #{trans_id}，修改后点击保存")
        self.add_btn.config(text="✓ 保存修改")
        
        self.notebook.select(0)
    
    def delete_selected(self):
        """删除选中的记录"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择要删除的记录！")
            return
        
        item = self.tree.item(selected[0])
        values = item['values']
        trans_id = values[0]
        type_display = values[1]
        amount = values[3]
        
        confirm = messagebox.askyesno(
            "确认删除", 
            f"确定要删除这条记录吗？\n\n类型: {type_display}\n金额: {amount}\n\n提示：删除的记录会备份到删除表中，可通过数据库恢复。"
        )
        
        if confirm:
            if self.db.delete_transaction(trans_id):
                messagebox.showinfo("成功", "记录已删除！")
                self.refresh_transactions()
                self.update_budget_status()
            else:
                messagebox.showerror("错误", "删除失败！")
    
    def export_to_excel(self):
        """导出数据到Excel"""
        if not EXCEL_AVAILABLE:
            messagebox.showerror(
                "错误", 
                "未安装openpyxl库！\n请运行: pip install openpyxl"
            )
            return
        
        default_name = f"账单_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            initialfile=default_name,
            filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")]
        )
        
        if not file_path:
            return
        
        try:
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "账单明细"
            
            headers = ["序号", "类型", "分类", "金额", "备注", "时间"]
            ws.append(headers)
            
            transactions = self.db.get_all_transactions()
            
            for trans in transactions:
                trans_id, trans_type, category_name, amount, remark, date = trans
                type_display = "收入" if trans_type == "income" else "支出"
                ws.append([trans_id, type_display, category_name, amount, remark, date])
            
            for col in ws.columns:
                max_length = 0
                column = col[0].column_letter
                for cell in col:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = (max_length + 2)
                ws.column_dimensions[column].width = adjusted_width
            
            summary_ws = wb.create_sheet("汇总统计")
            summary = self.db.get_summary()
            
            summary_ws.append(["统计项目", "金额"])
            summary_ws.append(["总收入", summary['total_income']])
            summary_ws.append(["总支出", summary['total_expense']])
            summary_ws.append(["结余", summary['balance']])
            
            wb.save(file_path)
            messagebox.showinfo("成功", f"数据已导出到：\n{file_path}")
            
        except Exception as e:
            messagebox.showerror("错误", f"导出失败：{str(e)}")
    
    def save_budget(self):
        """保存预算设置"""
        month = self.budget_month.get().strip()
        amount_str = self.budget_amount.get().strip()
        
        if not month:
            messagebox.showerror("错误", "请输入月份！")
            return
        
        if not amount_str:
            messagebox.showerror("错误", "请输入预算金额！")
            return
        
        try:
            amount = float(amount_str)
            if amount <= 0:
                raise ValueError("预算金额必须大于0")
        except ValueError:
            messagebox.showerror("错误", "请输入有效的预算金额！")
            return
        
        if self.db.set_budget(month, amount):
            messagebox.showinfo("成功", "预算设置成功！")
            self.update_budget_status()
        else:
            messagebox.showerror("错误", "预算设置失败！")
    
    def update_budget_status(self):
        """更新预算状态显示"""
        current_month = datetime.now().strftime("%Y-%m")
        budget_info = self.db.check_budget_exceeded(current_month)
        
        if not budget_info['budget_set']:
            for key in self.budget_info_labels:
                self.budget_info_labels[key].config(text="--")
            self.warning_label.config(text="")
            return
        
        budget = budget_info['budget']
        spent = budget_info['expense']
        remaining = budget_info['remaining']
        percent = (spent / budget * 100) if budget > 0 else 0
        
        self.budget_info_labels['budget'].config(text=f"￥{budget:.2f}")
        self.budget_info_labels['spent'].config(text=f"￥{spent:.2f}")
        self.budget_info_labels['remaining'].config(
            text=f"￥{remaining:.2f}",
            foreground="red" if remaining < 0 else "green"
        )
        self.budget_info_labels['percent'].config(text=f"{percent:.1f}%")
        
        if budget_info['exceeded']:
            self.warning_label.config(
                text=f"⚠️ 警告：本月预算已超额 ￥{abs(remaining):.2f}！",
                foreground="red"
            )
        elif percent >= 80:
            self.warning_label.config(
                text=f"⚠️ 提醒：本月预算已使用 {percent:.1f}%，请注意控制支出！",
                foreground="orange"
            )
        else:
            self.warning_label.config(text="")
    
    def check_budget_warning(self):
        """检查预算并显示警告"""
        current_month = datetime.now().strftime("%Y-%m")
        budget_info = self.db.check_budget_exceeded(current_month)
        
        if budget_info['budget_set']:
            percent = (budget_info['expense'] / budget_info['budget'] * 100) if budget_info['budget'] > 0 else 0
            
            if budget_info['exceeded']:
                messagebox.showwarning(
                    "预算警告",
                    f"⚠️ 本月预算已超额！\n\n"
                    f"预算总额：￥{budget_info['budget']:.2f}\n"
                    f"已支出：￥{budget_info['expense']:.2f}\n"
                    f"超额：￥{abs(budget_info['remaining']):.2f}"
                )
            elif percent >= 80:
                messagebox.showinfo(
                    "预算提醒",
                    f"💡 本月预算已使用 {percent:.1f}%\n\n"
                    f"预算总额：￥{budget_info['budget']:.2f}\n"
                    f"已支出：￥{budget_info['expense']:.2f}\n"
                    f"剩余：￥{budget_info['remaining']:.2f}\n\n"
                    f"请注意控制支出！"
                )
    
    def __del__(self):
        """析构函数，关闭数据库连接"""
        if hasattr(self, 'db'):
            self.db.close()


if __name__ == "__main__":
    root = tk.Tk()
    app = AccountingSystem(root)
    root.mainloop()
