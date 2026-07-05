import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog, scrolledtext
import pandas as pd
import numpy as np
import io
import requests
import random
import seaborn as sns
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
# Optional imports - Check availability of external libraries
try:
 from mpl_toolkits.basemap import Basemap
 BASEMAP_AVAILABLE = True
except Exception:
 BASEMAP_AVAILABLE = False
try:
 import geopandas as gpd
 GEOPANDAS_AVAILABLE = True
except Exception:
 GEOPANDAS_AVAILABLE = False
try:
 from sklearn.preprocessing import MinMaxScaler, StandardScaler, RobustScaler, Normalizer
 from sklearn.model_selection import train_test_split
 SKLEARN_AVAILABLE = True
except Exception:
 SKLEARN_AVAILABLE = False
# ---------- GLOBAL CONFIGURATION AND THEME SETUP (Adopted from com1.py) ----------
PRIMARY_COLOR = "#008080" # Deep Teal
ACCENT_COLOR = "#008080" # Light Teal/Cyan for highlights
BG_COLOR = "#F0F5F5" # Very light gray/blue background
PANEL_COLOR = "#FFFFFF" # White panels/frames
MUTED_TEXT_COLOR = '#263238' # Dark Gray Text
PRIMARY_HOVER = '#005555' # Darker Teal for hover effect
FONT_FAMILY = "Segoe UI"
# ---------------------------------------------------------------------------------
# ---------------- Utility helpers (UNCHANGED) ----------------
def load_file_dialog(parent, title='Select file'):
 """Opens a file dialog for CSV/Excel files."""
 return filedialog.askopenfilename(parent=parent, title=title,
 filetypes=[('CSV','*.csv'),('Excel','*.xlsx;*.xls')])
def load_df(path_or_url):
 """Load dataframe from a local path or URL (CSV or Excel)."""
 p = str(path_or_url).strip()
 if p.lower().startswith('http'):
 r = requests.get(p)
 r.raise_for_status()
 content = io.BytesIO(r.content)
 ctype = r.headers.get('content-type', '').lower()
 if p.lower().endswith('.csv') or 'text/csv' in ctype:
 return pd.read_csv(content, low_memory=False)
 else:
 return pd.read_excel(content)
 else:
 if p.lower().endswith('.csv'):
 return pd.read_csv(p, low_memory=False)
 else:
 return pd.read_excel(p)
def is_categorical(series: pd.Series):
 """Heuristic to decide if a series should be considered categorical."""
 try:
 if isinstance(series.dtype, pd.CategoricalDtype): return True
 except Exception: pass
 if pd.api.types.is_bool_dtype(series): return True
 if pd.api.types.is_object_dtype(series): return True
 n = series.dropna().nunique()
 if n > 0 and (n / max(1, len(series))) < 0.05 and n < 50:
 return True
 return False
def numeric_columns(df):
 return [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
def categorical_columns(df):
 return [c for c in df.columns if is_categorical(df[c])]
# ---------------- App Class ----------------
class DataExplorerApp(tk.Tk):
 def __init__(self):
 super().__init__()
 self.title('Smart Home Device Usage — Data Visualization & Exploration (Themed & Tabbed)')
 self.geometry('1220x820')
 self.protocol("WM_DELETE_WINDOW", self._on_close)
 # Color theme: using the deep teal palette from com1.py
 self.PALETTE = {
 'bg': BG_COLOR, 
 'panel': PANEL_COLOR, 
 'primary': PRIMARY_COLOR, 
 'primary_hover': PRIMARY_HOVER,  'accent': ACCENT_COLOR, 
 'muted_text': MUTED_TEXT_COLOR, 
 'muted2': '#6c7a7a' 
 }
 self.configure(bg=self.PALETTE['bg'])
 # Data slots: three slots (main, geospatial, timeseries)
 self.datasets = [None, None, None]
 self.roles = ['main', 'geospatial', 'timeseries']
 self.active_idx = None
 self.last_fig = None
 # UI elements references
 self.current_plot_canvas = None
 self.mod2_out_frame = None # Module 2 output frame
 self.plot_canvas_area = None # Module 3 plot area
 self.mod4_canvas_frame = None # Module 4 plot/table area
 self.mod5_canvas_frame = None # Module 5 plot/table area
 self.mod6_canvas_frame = None # Module 6 plot/table area
 self.mod4_status = None # Module 4 status label
 self.mod5_status = None # Module 5 status label
 self.ds_listbox = None # Module 1 listbox
 self.attr_text = None # Module 1 text area
 self.mod4_df = None
 self.mod5_df = None
 self.df6_local = None # Module 6 local dataframe
 
 # Module 3 variables needed for UI construction
 self.plot_type_var = tk.StringVar(value='Scatter')
 self.controls_frame = None
 
 # Module 1 variables for dynamic labels
 self._m1_name_vars = [] # Module 5 variable for Natural Language Combobox
 self.nl_query_var = tk.StringVar(value='Plot Incidents Count Over Time (Monthly)')
 
 self._setup_style()
 self._build_ui()
 
 def _on_close(self):
 try:
 plt.close('all')
 except:
 pass
 self.destroy()
 def _setup_style(self):
 """Configures the ttk style using the defined color palette."""
 style = ttk.Style(self)
 try:
 style.theme_use('clam')
 except Exception:
 pass
 
 # General Styles
 style.configure('.', font=(FONT_FAMILY, 10))
 style.configure('TLabel', background=self.PALETTE['bg'], foreground=self.PALETTE['muted_text'])
 style.configure('Card.TFrame', background=self.PALETTE['panel'])
 
 # Button Styles (Applying the primary color)
 style.configure('TButton', 
 background=self.PALETTE['primary'], 
 foreground='white', 
 font=(FONT_FAMILY, 10, 'bold'), 
 padding=6, 
 borderwidth=0)
 style.map('TButton',  background=[('active', self.PALETTE['primary_hover']), ('disabled', 'gray')]) 
 
 # Notebook (Tab) Styles - Unique look for tabs
 style.configure('TNotebook', background=self.PALETTE['bg'], borderwidth=0)
 style.configure('TNotebook.Tab', 
 background=self.PALETTE['accent'], # Light Teal for inactive tabs
 foreground=self.PALETTE['muted_text'],
 padding=[10, 5], 
 font=(FONT_FAMILY, 10, 'bold'))
 style.map('TNotebook.Tab', 
 background=[('selected', self.PALETTE['primary']), ('active', self.PALETTE['primary_hover'])],
 foreground=[('selected', 'white'), ('active', 'white')])
 # Treeview (Table) Styles
 style.configure('Treeview', background=self.PALETTE['panel'], fieldbackground=self.PALETTE['panel'], 
font=(FONT_FAMILY, 10))
 style.configure('Treeview.Heading', font=(FONT_FAMILY, 10, 'bold'), background=self.PALETTE['bg'])
 def _build_ui(self):
 """Builds the main UI using a ttk.Notebook for tabbed navigation."""
 
 # Application Header (Simplified)
 header = tk.Frame(self, bg=self.PALETTE['primary'], height=50)
 header.pack(side='top', fill='x')
 tk.Label(header, text='Smart Home Device Usage Explorer', bg=self.PALETTE['primary'],
 fg='white', font=(FONT_FAMILY, 16, 'bold')).pack(side='left', padx=14, pady=8)
 # Notebook for Tabbed Content
 self.notebook = ttk.Notebook(self)
 self.notebook.pack(expand=True, fill='both', padx=10, pady=10)
 # Add tabs using the new maker methods
 self.notebook.add(self._make_module1_tab(), text='1. Dataset & Management')
 self.notebook.add(self._make_module2_tab(), text='2. Subset & Sampling')
 self.notebook.add(self._make_module3_tab(), text='3. Basic Visualization')
 self.notebook.add(self._make_module4_tab(), text='4. Cleaning & Normalization')
 self.notebook.add(self._make_module5_tab(), text='5. Advanced Visualization')
 self.notebook.add(self._make_module6_tab(), text='6. Transformation & Wrangling')
 
 # ---------------- Helper Methods for Table/Message Display (UNCHANGED) ----------------
 def _show_table(self, df: pd.DataFrame, title='Data'):
 win = tk.Toplevel(self)
 win.title(title)
 tk.Label(win, text=f"{title} (Showing first {min(len(df), 500)} rows)", font=(FONT_FAMILY, 12, 
'bold')).pack(pady=5)
 frame = tk.Frame(win)
 frame.pack(fill='both', expand=True, padx=10, pady=10)
 tree = ttk.Treeview(frame, show='headings')
 tree.pack(side='left', fill='both', expand=True)
 cols = list(df.columns)
 tree['columns'] = cols
 for c in cols:
 tree.heading(c, text=c)
 tree.column(c, width=120, anchor='center')
 for _, row in df.head(500).iterrows():
 vals = [str(row[c]) for c in cols]
 tree.insert('', 'end', values=vals)
 vsb = ttk.Scrollbar(frame, orient='vertical', command=tree.yview)
 tree.configure(yscrollcommand=vsb.set)
 vsb.pack(side='right', fill='y')
 def _show_table_in_frame(self, df: pd.DataFrame, frame, title='Data'):
 for w in frame.winfo_children():
 w.destroy()
 lbl = tk.Label(frame, text=title, bg=self.PALETTE['panel'], anchor='w', font=(FONT_FAMILY, 10, 'bold'))
 lbl.pack(fill='x', padx=5, pady=(5,0)) 
 # Use a sub-frame for the Treeview and Scrollbar to ensure proper resizing
 table_frame = tk.Frame(frame, bg=self.PALETTE['panel'])
 table_frame.pack(fill='both', expand=True, padx=5, pady=5)
 
 tree = ttk.Treeview(table_frame, show='headings')
 tree.pack(side='left', fill='both', expand=True)
 
 # Add a horizontal scrollbar here to handle wide dataframes
 hsb = ttk.Scrollbar(table_frame, orient='horizontal', command=tree.xview)
 tree.configure(xscrollcommand=hsb.set)
 hsb.pack(side='bottom', fill='x')
 
 cols = list(df.columns)
 tree['columns'] = cols
 for c in cols:
 tree.heading(c, text=c)
 # Make column width dynamic based on a minimum of 100 or column name length
 tree.column(c, width=max(100, len(c) * 8), anchor='center') 
 for _, row in df.head(500).iterrows():
 vals = [str(row[c]) for c in cols]
 tree.insert('', 'end', values=vals)
 vsb = ttk.Scrollbar(table_frame, orient='vertical', command=tree.yview)
 tree.configure(yscrollcommand=vsb.set)
 vsb.pack(side='right', fill='y')
 def _show_message_in_frame(self, frame, message):
 for w in frame.winfo_children():
 w.destroy()
 tk.Label(frame, text=message, bg=self.PALETTE['panel'], 
 font=(FONT_FAMILY, 12)).pack(padx=20, pady=20)
 
 def _mk_labelcomb(self, text, choices, container):
 f = tk.Frame(container, bg=self.PALETTE['panel'])
 f.pack(side='left', padx=8, pady=4)
 tk.Label(f, text=text + ':', bg=self.PALETTE['panel']).pack(side='left', padx=4)
 cb = ttk.Combobox(f, values=choices, state='readonly', width=20)
 if choices:
 cb.set(choices[0])
 cb.pack(side='left', padx=4)
 return cb
 # ---------------- Module 1 Logic (Slot Actions Size Reduced) ----------------
 
 # Helper to retrieve slot data safely
 def _get_slot_data(self, idx):
 slot = self.datasets[idx]
 if not slot or 'df' not in slot or slot['df'].empty:
 messagebox.showwarning('Empty', f'Slot {idx+1} is empty or has no dataframe')
 return None, None
 return idx, slot
 def edit_description(self, idx):
 cur = self.datasets[idx]
 initial = cur['desc'] if cur else ''
 desc = simpledialog.askstring('Description', f'Enter description for Slot {idx+1}:', initialvalue=initial)
 if desc is None: return
 if not self.datasets[idx]:
 self.datasets[idx] = {'name': f'Slot{idx+1}_untitled', 'df': pd.DataFrame(), 'role': self.roles[idx], 'desc': desc}
 else:
 self.datasets[idx]['desc'] = desc
 messagebox.showinfo('Saved', f'Description saved for Slot {idx+1}')
 self._refresh_ds_list()
 def module1_load_dataset(self, idx):
 """Load data into a specific slot."""
 path = load_file_dialog(self, title=f'Load dataset for Slot {idx+1}')
 if not path: url = simpledialog.askstring('URL', 'Enter CSV/XLSX URL (leave blank to cancel):')
 if not url: return
 try: df = load_df(url)
 except Exception as e: messagebox.showerror('Error', str(e)); return
 else:
 try: df = load_df(path)
 except Exception as e: messagebox.showerror('Error', str(e)); return
 if not self.datasets[idx]:
 self.datasets[idx] = {'name': os.path.basename(path) if path else url, 'df': df, 'role': self.roles[idx], 'desc': ''}
 else:
 self.datasets[idx]['df'] = df
 self.datasets[idx]['name'] = os.path.basename(path) if path else url
 
 messagebox.showinfo('Loaded', f'Loaded {df.shape[0]}x{df.shape[1]} to Slot {idx+1}')
 self._refresh_ds_list()
 def _refresh_ds_list(self):
 if not self.ds_listbox: return
 self.ds_listbox.delete(0, 'end')
 for i, slot in enumerate(self.datasets):
 label = f'Slot {i+1} ({self.roles[i]}) - '
 if slot and 'df' in slot and not slot['df'].empty:
 label += f"{slot.get('name','(unnamed)')} ({slot['df'].shape[0]}x{slot['df'].shape[1]})"
 elif slot and slot.get('name'):
 label += slot.get('name') + ' (empty df)'
 else:
 label += 'Empty'
 self.ds_listbox.insert('end', label)
 
 # Update the Name Labels
 if i < len(self._m1_name_vars):
 self._m1_name_vars[i].set(slot.get('name', 'Empty') if slot else 'Empty')
 # Renamed/Refactored from module1_show_full
 def module1_view_dataset(self, idx):
 # FIX: Check if self.datasets[idx] is not None before trying to access keys
 slot = self.datasets[idx]
 if not slot or 'df' not in slot or slot['df'].empty:
 messagebox.showwarning('Empty', f'Slot {idx+1} is empty or has no dataframe')
 return
 
 self._show_table(slot['df'], title=f"Slot {idx+1} - {slot.get('name')}")
 # Refactored to accept an optional index and improve formatting
 def module1_show_attributes(self, idx=None, auto=False):
 # Determine which slot to show attributes for
 if idx is not None:
 slot_idx = idx
 elif self.active_idx is not None and (auto or idx is None):
 slot_idx = self.active_idx
 # If no index is provided, use the active slot (or slot 0 if none is active)
 else:
 slot_idx = self.active_idx if self.active_idx is not None else 0 
 slot = self.datasets[slot_idx] if slot_idx is not None and len(self.datasets) > slot_idx else None
 
 if not slot or 'df' not in slot:
 if self.attr_text:
 self.attr_text.delete('1.0', 'end')
 self.attr_text.insert('end', f'Slot {slot_idx+1} is currently empty or has no dataframe.')
 return
 df = slot['df']
 if self.attr_text:
 self.attr_text.delete('1.0', 'end')
 self.attr_text.insert('end', f"Slot {slot_idx+1}: {slot.get('name')}\nRole: {slot.get('role')}\nRows: {df.shape[0]} 
Columns: {df.shape[1]}\n\n")
 self.attr_text.insert('end', f"Description:\n{slot.get('desc','(no description)')}\n\n")
 num_cols = numeric_columns(df)
 if num_cols:
 self.attr_text.insert('end', '--- Numeric columns ---\n')
 for c in num_cols:
 s = df[c].dropna()
 if s.empty:
 self.attr_text.insert('end', f'{c}: no non-missing values\n---------------------------------\n'); continue
 
 # Calculate all stats first
 mean = s.mean()
 median = s.median()
 mode = s.mode().iloc[0] if not s.mode().empty else 'NA'
 q1 = s.quantile(0.25)
 q3 = s.quantile(0.75)
 std = s.std()
 
 # Format output vertically to avoid horizontal scrolling
 output = f"""{c}:
 Mean: {mean:.4g} | Median: {median:.4g} | Mode: {mode}
 Std Dev: {std:.4g} | Q1: {q1:.4g} | Q3: {q3:.4g}
 Min: {s.min():.4g} | Max: {s.max():.4g}
 ---------------------------------
 """
 self.attr_text.insert('end', output)
 self.attr_text.insert('end', '\n')
 else:
 self.attr_text.insert('end', 'No numeric columns.\n\n')
 cat_cols = categorical_columns(df)
 if cat_cols: self.attr_text.insert('end', '--- Categorical columns ---\n')
 for c in cat_cols:
 s = df[c].astype(object)
 counts = s.value_counts(dropna=False).head(8)
 self.attr_text.insert('end', f'{c} | unique: {s.nunique(dropna=True)} missing: 
{s.isna().sum()}\n{counts.to_string()}\n\n')
 else:
 self.attr_text.insert('end', 'No categorical columns.\n\n')
 # Renamed/Refactored from module1_set_active
 def module1_set_active_slot(self, idx):
 slot = self.datasets[idx]
 if not slot or 'df' not in slot or slot['df'].empty:
 messagebox.showwarning('Empty', f'Slot {idx+1} has no dataframe to set active')
 return
 self.active_idx = idx
 messagebox.showinfo('Active', f'Set Slot {idx+1} as active dataset')
 def _make_module1_tab(self):
 frame = ttk.Frame(self.notebook, padding=12, style='Card.TFrame')
 
 header = tk.Label(frame, text='Dataset Management & Information', font=(FONT_FAMILY, 14, 'bold'),
 bg=self.PALETTE['bg'], anchor='w')
 header.pack(fill='x', pady=(0,8))
 # Main container for the entire module content
 main_container = tk.Frame(frame, bg=self.PALETTE['panel'], padx=12, pady=12)
 main_container.pack(fill='both', expand=True)
 # ------------------------------------------------------------------
 # TOP SECTION: Dataset Slots and Controls (Loading, View, Active)
 # ------------------------------------------------------------------
 top_frame = tk.Frame(main_container, bg=self.PALETTE['panel'])
 top_frame.pack(fill='x', pady=(0, 10))
 # 1. Dataset Listbox (Left-aligned in the top section)
 listbox_frame = tk.Frame(top_frame, bg=self.PALETTE['panel'])
 listbox_frame.pack(side='left', fill='y', padx=(0, 10))
 
 tk.Label(listbox_frame, text="Dataset Slots (Max 3)", font=(FONT_FAMILY, 10, 'bold'), 
bg=self.PALETTE['panel']).pack(pady=(0, 5))
 
 self.ds_listbox = tk.Listbox(listbox_frame, height=5, width=45, font=(FONT_FAMILY, 10), 
 fg=self.PALETTE['muted_text'], bg=self.PALETTE['bg'])
 self.ds_listbox.pack(pady=5, padx=5)
 self.ds_listbox.bind('<<ListboxSelect>>', 
 lambda e: self.module1_show_attributes(self.ds_listbox.curselection()[0] if 
self.ds_listbox.curselection() else None))
 
 self._refresh_ds_list() # Initial refresh
 # --- User requested: remove/hide the Dataset Slots box visually. We'll keep it in code but hide it from the UI ---
 try:
 self.ds_listbox.pack_forget() # hide the listbox while keeping slot actions and summary area intact
 except Exception:
 pass
 # 2. Control Buttons for each slot (Right-aligned in the top section)
 controls_frame = tk.Frame(top_frame, bg=self.PALETTE['panel'])
 controls_frame.pack(side='left', fill='y', expand=True)
 tk.Label(controls_frame, text="Slot Actions:", font=(FONT_FAMILY, 12, 'bold'), bg=self.PALETTE['panel'], 
anchor='w').pack(fill='x', pady=(0, 5))
 
 for i in range(3):
 self._m1_name_vars.append(tk.StringVar(value='Empty'))
 # *** FIX: Reduced pady/padx for the LabelFrame
 f = tk.LabelFrame(controls_frame, text=f"Slot {i+1} ({self.roles[i]})", bg=self.PALETTE['panel'], 
font=(FONT_FAMILY, 10, 'bold'), padx=2, pady=2)
 f.pack(fill='x', pady=1, padx=2) # *** FIX: Reduced pady/padx for the pack
 tk.Label(f, textvariable=self._m1_name_vars[i], bg=self.PALETTE['panel'], fg=self.PALETTE['primary'], 
anchor='w').pack(fill='x', padx=5, pady=(2, 0))
 row = tk.Frame(f, bg=self.PALETTE['panel'])
 row.pack(fill='x', pady=2) # *** FIX: Reduced pady for the row frame
 
 # *** FIX: Reduced padx for all buttons
 ttk.Button(row, text='Load', command=lambda i=i: self.module1_load_dataset(i)).pack(side='left', padx=2)
 ttk.Button(row, text='View', command=lambda i=i: self.module1_view_dataset(i)).pack(side='left', padx=2)
 ttk.Button(row, text='Info', command=lambda i=i: self.module1_show_attributes(i)).pack(side='left', padx=2)
 ttk.Button(row, text='Active', command=lambda i=i: self.module1_set_active_slot(i)).pack(side='left', padx=2)
 ttk.Button(row, text='Desc', command=lambda i=i: self.edit_description(i)).pack(side='left', padx=2)
 
 # ------------------------------------------------------------------
 # BOTTOM SECTION: Attributes & Summary (Output Display)
 # ------------------------------------------------------------------
 bottom_frame = tk.Frame(main_container, bg=self.PALETTE['panel'])
 bottom_frame.pack(fill='both', expand=True, pady=(10, 0))
 
 tk.Label(bottom_frame, text="Attribute & Summary Information", font=(FONT_FAMILY, 10, 'bold'), 
bg=self.PALETTE['panel']).pack(fill='x', pady=(0, 5))
 
 # *** CHANGE: Set height to a smaller value (e.g., 10) to allow expand=True to take over more space ***
 self.attr_text = scrolledtext.ScrolledText(bottom_frame, wrap='word', height=10, font=(FONT_FAMILY, 10), 
 bg=self.PALETTE['bg'], fg=self.PALETTE['muted_text'])
 self.attr_text.pack(fill='both', expand=True)
 # Initial message for the output area
 self.module1_show_attributes(idx=0, auto=True) 
 return frame
 # --------------------------------------------------------
 # ---------------- Module 2 Logic (UNCHANGED) ----------------
 
 def _make_module2_tab(self):
 frame = ttk.Frame(self.notebook, padding=12, style='Card.TFrame')
 header = tk.Label(frame, text='Data Subsetting & Sampling', font=(FONT_FAMILY, 14, 'bold'),
 bg=self.PALETTE['bg'], anchor='w')
 header.pack(fill='x', pady=(0,8))
 container = tk.Frame(frame, bg=self.PALETTE['panel'], padx=12, pady=12)
 container.pack(fill='both', expand=True)
 control_frame = tk.Frame(container, bg=self.PALETTE['panel'])
 control_frame.pack(fill='x', pady=5)
 ttk.Button(control_frame, text='Select Active Slot', command=self.module2_pick_active).pack(side='left', 
padx=5)
 ttk.Button(control_frame, text='View Active Data', command=self.module2_show_active).pack(side='left', 
padx=5)
 ttk.Button(control_frame, text='Random Sample', command=self.module2_sample_rows).pack(side='left', 
padx=5)
 ttk.Button(control_frame, text='Random', command=self.module2_random_rows).pack(side='left', padx=5)
 
 # *** CHANGE: The Drop Columns button now uses a Listbox in its command ***
 ttk.Button(control_frame, text='Drop Columns', command=self.module2_drop_columns).pack(side='left', 
padx=5)
 
 ttk.Button(control_frame, text='Filter Rows', command=self.module2_filter_rows).pack(side='left', padx=5)
 
 self.mod2_out_frame = tk.Frame(container, bg=self.PALETTE['panel'])
 self.mod2_out_frame.pack(fill='both', expand=True, pady=10)
 self._show_message_in_frame(self.mod2_out_frame, 'Select an Active Slot and an operation.')
 return frame
 
 # ... (module2_pick_active, module2_show_active, module2_sample_rows, module2_filter_rows remain 
unchanged) ...
 def module2_pick_active(self):
 if not any(self.datasets): messagebox.showwarning('No datasets', 'Load datasets first'); return
 slot = simpledialog.askinteger('Pick slot', 'Enter slot number (1-3) to set active', minvalue=1, maxvalue=3)
 if not slot: return
 idx = slot - 1
 if not self.datasets[idx] or 'df' not in self.datasets[idx] or self.datasets[idx]['df'].empty:
 messagebox.showwarning('Empty', 'Selected slot has no dataframe'); return
 self.active_idx = idx
 self._show_message_in_frame(self.mod2_out_frame, f'Set Slot {slot} as active')
 def module2_show_active(self):
 if self.active_idx is None: messagebox.showwarning('No active', 'No active dataset selected'); return
 df = self.datasets[self.active_idx]['df']
 self._show_table_in_frame(df, self.mod2_out_frame, title=f'Active Slot {self.active_idx+1}')
 def module2_sample_rows(self):
 if self.active_idx is None: messagebox.showwarning('No active', 'No active dataset selected'); return
 df = self.datasets[self.active_idx]['df']
 n = simpledialog.askstring('Random sample', 'Enter number of rows (or fraction 0.1 for 10%):', initialvalue='5')
 if n is None: return
 try:
 if '.' in n:
 frac = float(n)
 sample = df.sample(frac=max(0.0, min(1.0, frac)))
 else:
 k = int(n)
 sample = df.sample(n=min(k, len(df)))
 self._show_table_in_frame(sample, self.mod2_out_frame, title=f'Random Sample ({len(sample)} rows)')
 except Exception as e: messagebox.showerror('Sample Error', str(e))
 def module2_random_rows(self):
 """Choose a random number of rows between 1 and the dataframe length and display them."""
 if self.active_idx is None: messagebox.showwarning('No active', 'No active dataset selected'); return
 df = self.datasets[self.active_idx]['df']
 if df is None or df.empty: messagebox.showwarning('Empty', 'Active dataset is empty'); return
 import random
 n = random.randint(1, max(1, len(df)))
 sample = df.sample(n=min(n, len(df)))
 self._show_table_in_frame(sample, self.mod2_out_frame, title=f'Random Sample (auto) - {len(sample)} rows')
 self.mod2_out_frame.update()
 # *** NEW IMPLEMENTATION: Uses a Toplevel window with a multi-select Listbox ***
 def module2_drop_columns(self):
 if self.active_idx is None: 
 messagebox.showwarning('No active', 'No active dataset selected'); return
 df = self.datasets[self.active_idx]['df']
 
 if df.empty:
 messagebox.showwarning('Empty', 'Active dataset is empty.'); return
 # 1. Create a Toplevel window for column selection
 win = tk.Toplevel(self)
 win.title('Select Columns to Drop')
 win.transient(self) # Keep window above parent
 win.grab_set() # Modal behavior
 win.lift()
 tk.Label(win, text="Select one or more columns (Ctrl/Shift+Click for multiple):", 
 font=(FONT_FAMILY, 10, 'bold'), padx=10, pady=10).pack()
 list_frame = tk.Frame(win, padx=10, pady=5)
 list_frame.pack(fill='both', expand=True)
 # 2. Listbox for Multi-selection
 cols = list(df.columns)
 col_listbox = tk.Listbox(list_frame, selectmode=tk.MULTIPLE, height=min(15, len(cols)), width=40, 
font=(FONT_FAMILY, 10))
 col_listbox.pack(side='left', fill='both', expand=True) 
 # Add scrollbar
 vsb = ttk.Scrollbar(list_frame, orient='vertical', command=col_listbox.yview)
 col_listbox.configure(yscrollcommand=vsb.set)
 vsb.pack(side='right', fill='y')
 for c in cols:
 col_listbox.insert(tk.END, c)
 # 3. Drop action function
 def perform_drop():
 selected_indices = col_listbox.curselection()
 cols_to_drop = [col_listbox.get(i) for i in selected_indices]
 
 if not cols_to_drop:
 messagebox.showwarning('Invalid', 'No columns selected to drop.'); return
 
 try:
 # Use assignment instead of inplace=True
 new_df = df.drop(columns=cols_to_drop)
 self.datasets[self.active_idx]['df'] = new_df
 
 self._show_table_in_frame(new_df, self.mod2_out_frame, title=f'Columns dropped: {cols_to_drop}')
 messagebox.showinfo('Dropped', f'Dropped {len(cols_to_drop)} columns. New shape: {new_df.shape}')
 win.destroy()
 except Exception as e: 
 messagebox.showerror('Drop Error', str(e))
 
 # 4. Confirmation Button
 btn_drop = ttk.Button(win, text='Drop Selected Columns', command=perform_drop)
 btn_drop.pack(pady=10)
 
 win.wait_window()
 def module2_filter_rows(self):
 if self.active_idx is None: messagebox.showwarning('No active', 'No active dataset selected'); return
 df = self.datasets[self.active_idx]['df']
 query = simpledialog.askstring('Filter rows', 'Enter pandas query string (e.g., "age > 30 and city == \'NY\'"):')
 if not query: return
 try:
 filtered_df = df.query(query)
 self._show_table_in_frame(filtered_df, self.mod2_out_frame, title=f'Filtered Rows ({len(filtered_df)} rows)')
 messagebox.showinfo('Filtered', f'Filtered to {len(filtered_df)} rows.')
 except Exception as e: messagebox.showerror('Filter Error', str(e))
 
 # ---------------- Module 3 Logic (UNCHANGED) ----------------
 # ... (Module 3 code remains unchanged) ...
 def _make_module3_tab(self):
 frame = ttk.Frame(self.notebook, padding=12, style='Card.TFrame')
 header = tk.Label(frame, text='Basic Data Visualization', font=(FONT_FAMILY, 14, 'bold'),
 bg=self.PALETTE['bg'], anchor='w')
 header.pack(fill='x', pady=(0,8))
 container = tk.Frame(frame, bg=self.PALETTE['panel'], padx=12, pady=12)
 container.pack(fill='both', expand=True)
 # Control Frame (top)
 control_frame_top = tk.Frame(container, bg=self.PALETTE['panel'])
 control_frame_top.pack(fill='x', pady=(0, 10))
 ttk.Button(control_frame_top, text='Load Data to Active Slot', command=self.module3_load).pack(side='left', 
padx=5)
 ttk.Button(control_frame_top, text='Show Attributes', 
command=self.module3_show_attributes).pack(side='left', padx=5)
 tk.Label(control_frame_top, text="Plot Type:", bg=self.PALETTE['panel']).pack(side='left', padx=(20, 5))
 
 plot_types = ['Scatter', 'Line', 'Bar Plot', 'Histogram', 'Density', 'Box Plot', 'Area', 'Pie']
 cb_ptype = ttk.Combobox(control_frame_top, textvariable=self.plot_type_var, values=plot_types, 
state='readonly', width=15)
 cb_ptype.set('Scatter')
 cb_ptype.pack(side='left', padx=5)
 cb_ptype.bind('<<ComboboxSelected>>', lambda e: self.module3_show_controls())
 
 ttk.Button(control_frame_top, text='Configure Plot', command=self.module3_show_controls).pack(side='left', 
padx=(15, 5))
 
 # Plot Controls Frame (middle) - Populated dynamically
 self.controls_frame = tk.Frame(container, bg=self.PALETTE['panel'], bd=1, relief='groove', padx=5, pady=5)
 self.controls_frame.pack(fill='x', pady=5)
 
 # Plot Canvas Area (bottom)
 self.plot_canvas_area = tk.Frame(container, bg=self.PALETTE['bg'], bd=2, relief='sunken')
 self.plot_canvas_area.pack(fill='both', expand=True, pady=10)
 
 self.module3_show_controls() # Initialize controls
 
 return frame
 
 def module3_load(self):
 path = load_file_dialog(self, title='Load dataset for visualization')
 if not path: 
 url = simpledialog.askstring('URL', 'Enter CSV/XLSX URL (leave blank to cancel):')
 if not url: return
 try: df = load_df(url)
 except Exception as e: messagebox.showerror('Error', str(e)); return
 else:
 try: df = load_df(path)
 except Exception as e: messagebox.showerror('Error', str(e)); return
 
 idx = self.active_idx if self.active_idx is not None else 0
 if not self.datasets[idx]:
 self.datasets[idx] = {'name': os.path.basename(path) if path else url, 'df': df, 'role': self.roles[idx], 'desc': ''}
 else:
 self.datasets[idx]['df'] = df
 self.datasets[idx]['name'] = os.path.basename(path) if path else url
 self.active_idx = idx
 messagebox.showinfo('Loaded', f'Loaded to active Slot {idx+1}')
 self.module3_show_controls()
 
 def module3_show_attributes(self):
 # Simply switch to the first tab (Module 1) and show attributes for the active slot
 self.notebook.select(0)
 self.module1_show_attributes(idx=self.active_idx, auto=True)
 def module3_show_controls(self):
 for w in self.controls_frame.winfo_children(): w.destroy()
 
 if self.active_idx is None or 'df' not in self.datasets[self.active_idx]:
 tk.Label(self.controls_frame, text='No active dataset loaded.', bg=self.PALETTE['panel']).pack(padx=10)
 return
 
 df = self.datasets[self.active_idx]['df']
 num_cols = numeric_columns(df)
 cat_cols = categorical_columns(df)
 
 ptype = self.plot_type_var.get()
 ctrl = self.controls_frame
 if ptype in ['Bar Plot', 'Box Plot', 'Pie']:
 x_choices = cat_cols if cat_cols else list(df.columns)
 y_choices = num_cols
 elif ptype in ['Line', 'Scatter', 'Area']:
 x_choices = num_cols if num_cols else list(df.columns)
 y_choices = num_cols
 elif ptype in ['Histogram', 'Density']:
 x_choices = num_cols
 y_choices = []
 else:
 x_choices = list(df.columns)
 y_choices = num_cols
 cb_x = self._mk_labelcomb('X', x_choices, ctrl)
 cb_y = None
 if y_choices:
 cb_y = self._mk_labelcomb('Y', y_choices, ctrl)
 bins_var = tk.StringVar(value='30')
 # Replace the single checkbox with a combobox offering three scaling/transform options
 density_choice_var = tk.StringVar(value='None')
 density_options = ['None', 'Density (normalize)', 'Robust', 'Standardised']
 if ptype in ['Histogram']:
 tk.Label(ctrl, text='Bins', bg=self.PALETTE['panel']).pack(side='left', padx=4)
 ttk.Entry(ctrl, textvariable=bins_var, width=6).pack(side='left', padx=4)
 tk.Label(ctrl, text='Transform:', bg=self.PALETTE['panel']).pack(side='left', padx=6)
 ttk.Combobox(ctrl, textvariable=density_choice_var, values=density_options, state='readonly', 
width=18).pack(side='left', padx=4)
 
 ttk.Button(ctrl, text='Plot', 
 command=lambda: self.module3_plot(ptype, cb_x.get(), cb_y.get() if cb_y else None, 
density_choice_var.get(), bins_var.get())
 ).pack(side='left', padx=6)
 ttk.Button(ctrl, text='Save plot', command=self.module3_save_plot).pack(side='left', padx=6)
 
 for w in self.plot_canvas_area.winfo_children(): w.destroy()
 def module3_plot(self, ptype, x, y, density_choice='None', bins_val=None):
 if self.active_idx is None or 'df' not in self.datasets[self.active_idx]:
 messagebox.showwarning('No data', 'Load an active dataset first'); return
 df = self.datasets[self.active_idx]['df'].copy()
 for w in self.plot_canvas_area.winfo_children(): w.destroy()
 
 fig, ax = plt.subplots(figsize=(10, 6))
 
 try:
 if ptype == 'Bar Plot':
 if not x or not y: messagebox.showwarning('Select', 'Bar Plot requires categorical X and numeric Y'); return
 sns.barplot(data=df, x=x, y=y, ax=ax, palette='viridis'); ax.set_title(f'Bar Plot of {y} by {x}')
 elif ptype == 'Scatter':
 if not x or not y: messagebox.showwarning('Select', 'Scatter requires X and Y columns'); return
 sns.scatterplot(data=df, x=x, y=y, ax=ax, hue=x if is_categorical(df[x]) else None, palette='viridis'); 
ax.set_title(f'Scatter Plot: {x} vs {y}')
 elif ptype == 'Histogram':
 if not x: messagebox.showwarning('Select', 'Histogram requires an X column'); return
 bins = int(bins_val) if bins_val and bins_val.isdigit() else 30
 # If a transform choice selected, apply transforms and plot them on the same axes for comparison
 try:
 series = df[x].dropna().astype(float)
 except Exception:
 messagebox.showwarning('Type', 'Selected column cannot be converted to numeric for histogram'); 
return
 if density_choice in ['None', 'Density (normalize)']:
 sns.histplot(series, ax=ax, kde=(density_choice=='Density (normalize)'), bins=bins, label='Original')
 if density_choice in ['Robust', 'Standardised'] and SKLEARN_AVAILABLE:
 from sklearn.preprocessing import RobustScaler, StandardScaler
 import numpy as _np
 vals = series.values.reshape(-1,1)
 if density_choice == 'Robust':
 t = RobustScaler().fit_transform(vals).ravel()
 else:
 t = StandardScaler().fit_transform(vals).ravel()
 sns.kdeplot(t, ax=ax, fill=False, label=f'{density_choice} (kde)')
 # Also plot histogram of transformed values
 sns.histplot(t, ax=ax, bins=bins, alpha=0.3)
 ax.set_title(f'Histogram of {x} (Bins: {bins})')
 ax.legend()
 elif ptype == 'Box Plot':
 if not x or not y: messagebox.showwarning('Select', 'Box Plot requires categorical X and numeric Y'); return
 sns.boxplot(data=df, x=x, y=y, ax=ax, palette='viridis'); ax.set_title(f'Box Plot of {y} by {x}')
 elif ptype == 'Line':
 if not x or not y: messagebox.showwarning('Select', 'Line Plot requires X and Y columns'); return
 df.plot(x=x, y=y, kind='line', ax=ax, color=self.PALETTE['primary']); ax.set_title(f'Line Plot: {y} over {x}')
 elif ptype == 'Density':
 if not x: messagebox.showwarning('Select', 'Density requires a numeric X'); return
 sns.kdeplot(data=df, x=x, ax=ax, fill=True, color=self.PALETTE['primary']); ax.set_title(f'Density Plot of {x}')
 elif ptype == 'Area':
 numcols = numeric_columns(df)
 if not numcols: messagebox.showwarning('No numeric', 'No numeric columns to plot area'); return
 df[numcols].plot.area(ax=ax); ax.set_title('Area Plot (All Numeric Columns)')
 elif ptype == 'Pie':
 if not x: messagebox.showwarning('Select', 'Pie requires a categorical X'); return
 counts = df[x].value_counts().head(10)
 ax.pie(counts.values, labels=counts.index, autopct='%1.1f%%'); ax.axis('equal'); ax.set_title(f'Pie Chart of 
{x}')
 else:
 messagebox.showwarning('Unknown', f'Unknown plot type: {ptype}'); return
 
 plt.tight_layout()
 canvas = FigureCanvasTkAgg(fig, master=self.plot_canvas_area)
 canvas.draw()
 canvas.get_tk_widget().pack(fill='both', expand=True)
 self.current_plot_canvas = canvas
 self.last_fig = fig
 except Exception as e: messagebox.showerror('Plot error', str(e))
 def module3_save_plot(self):
 if not self.last_fig: messagebox.showwarning('No plot', 'No plot to save'); return
 path = filedialog.asksaveasfilename(defaultextension='.png', filetypes=[('PNG','*.png'), ('JPEG','*.jpg'), 
('PDF','*.pdf')])
 if path:
 try:
 self.last_fig.savefig(path)
 messagebox.showinfo('Saved', f'Plot saved to {path}')
 except Exception as e: messagebox.showerror('Save Error', str(e))
 # ---------------- Module 4 Logic (UNCHANGED) ----------------
 def _make_module4_tab(self):
 frame = ttk.Frame(self.notebook, padding=12, style='Card.TFrame')
 header = tk.Label(frame, text='Data Cleaning, Imputation & Normalization', font=(FONT_FAMILY, 14, 'bold'),
 bg=self.PALETTE['bg'], anchor='w')
 header.pack(fill='x', pady=(0,8))
 container = tk.Frame(frame, bg=self.PALETTE['panel'], padx=12, pady=12)
 container.pack(fill='both', expand=True)
 control_frame = tk.Frame(container, bg=self.PALETTE['panel'])
 control_frame.pack(fill='x', pady=5)
 ttk.Button(control_frame, text='Load Active Data', command=self.module4_load_active).pack(side='left', 
padx=5)
 ttk.Button(control_frame, text='Dummies (Categorical)', command=self.module4_dummies).pack(side='left', 
padx=5)
 ttk.Button(control_frame, text='Outliers (Boxplot)', command=self.module4_outliers).pack(side='left', padx=5)
 ttk.Button(control_frame, text='Missing Values', command=self.module4_missing_values).pack(side='left', 
padx=5)
 ttk.Button(control_frame, text='Treat Missing Data', command=self.module4_treat_missing).pack(side='left', 
padx=5)
 ttk.Button(control_frame, text='Normalize/Scale', command=self.module4_normalize).pack(side='left', padx=5)
 ttk.Button(control_frame, text='Save Cleaned Data', command=self.module4_save).pack(side='left', padx=5)
 
 self.mod4_status = tk.Label(control_frame, text="Status: Load Active Slot Data", bg=self.PALETTE['panel'])
 self.mod4_status.pack(side='right', padx=10)
 self.mod4_canvas_frame = tk.Frame(container, bg=self.PALETTE['panel'])
 self.mod4_canvas_frame.pack(fill='both', expand=True, pady=10)
 self._show_message_in_frame(self.mod4_canvas_frame, 'Output will appear here.')
 return frame
 def module4_load_active(self):
 if self.active_idx is None or 'df' not in self.datasets[self.active_idx]:
 messagebox.showwarning('No data', 'Select an active dataset in Module 1 first.'); return
 self.mod4_df = self.datasets[self.active_idx]['df'].copy()
 self.mod4_status.config(text=f"Status: Loaded Slot {self.active_idx+1} 
({self.mod4_df.shape[0]}x{self.mod4_df.shape[1]})")
 self._show_table_in_frame(self.mod4_df, self.mod4_canvas_frame, title='Loaded Dataset Head')
 def module4_dummies(self):
 if self.mod4_df is None: 
 messagebox.showwarning('No data', 'Load dataset first'); return 
 
 # Filter categorical columns to prevent runaway memory usage
 cat_cols = []
 MAX_CARDINALITY = 50 
 
 for c in self.mod4_df.select_dtypes(exclude=[np.number]).columns:
 # Check for high cardinality
 if self.mod4_df[c].nunique() <= MAX_CARDINALITY:
 cat_cols.append(c)
 
 if not cat_cols: 
 messagebox.showinfo('Info', f'No categorical columns with <= {MAX_CARDINALITY} unique values were found 
to convert to dummies.'); 
 return 
 
 try:
 initial_shape = self.mod4_df.shape
 # Perform the conversion only on low-cardinality columns
 self.mod4_df = pd.get_dummies(self.mod4_df, columns=cat_cols, dummy_na=False)
 new_shape = self.mod4_df.shape
 self.mod4_status.config(text=f'Dummy variables created for: {cat_cols}. Shape changed from {initial_shape} to 
{new_shape}')
 self._show_table_in_frame(self.mod4_df, self.mod4_canvas_frame, title='Dataset with Dummies (Filtered)')
 except Exception as e:
 # Catch exceptions like MemoryError or excessive computation time
 messagebox.showerror('Dummy Error (Performance/Memory)', 
 f'An error occurred during dummy conversion. The selected columns might still be too large. Error: 
{str(e)}')
 def module4_outliers(self):
 if self.mod4_df is None: messagebox.showwarning('No data', 'Load dataset first'); return 
 for w in self.mod4_canvas_frame.winfo_children(): w.destroy()
 num_cols = numeric_columns(self.mod4_df)
 fig, ax = plt.subplots(figsize=(8,5))
 if len(num_cols) > 0:
 self.mod4_df[num_cols].boxplot(ax=ax); ax.set_title('Outliers Detection (Boxplot)')
 else:
 ax.text(0.5, 0.5, 'No numeric columns', ha='center')
 canvas = FigureCanvasTkAgg(fig, master=self.mod4_canvas_frame)
 canvas.draw(); canvas.get_tk_widget().pack(fill='both', expand=True)
 self.current_plot_canvas = canvas
 def module4_missing_values(self):
 if self.mod4_df is None: messagebox.showwarning('No data', 'Load dataset first'); return 
 miss = self.mod4_df.isna().sum()
 self.mod4_status.config(text='Missing values counted — see table below') 
 df_miss = miss.reset_index(); df_miss.columns = ['column', 'missing']
 df_miss = df_miss[df_miss['missing'] > 0]
 self._show_table_in_frame(df_miss, self.mod4_canvas_frame, title='Missing values by Column')
 def module4_treat_missing(self):
 if self.mod4_df is None: messagebox.showwarning('No data', 'Load dataset first'); return
 method = simpledialog.askstring('Treatment', 'Enter treatment (drop_rows / fill_mean / fill_median / 
fill_mode):', initialvalue='fill_median')
 if not method: return
 try:
 if method == 'drop_rows':
 self.mod4_df = self.mod4_df.dropna()
 elif method in ['fill_mean', 'fill_median', 'fill_mode']:
 for c in self.mod4_df.columns:
 if pd.api.types.is_numeric_dtype(self.mod4_df[c]):
 fill_value = self.mod4_df[c].mean() if method == 'fill_mean' else self.mod4_df[c].median()
 self.mod4_df[c] = self.mod4_df[c].fillna(fill_value)
 elif method == 'fill_mode':
 mode_val = self.mod4_df[c].mode()
 if not mode_val.empty: self.mod4_df[c] = self.mod4_df[c].fillna(mode_val[0])
 else:
 messagebox.showwarning('Invalid Method', 'Method not recognized.'); return
 
 self.mod4_status.config(text=f'Missing values treated using {method}. New shape: {self.mod4_df.shape}')
 self._show_table_in_frame(self.mod4_df.head(20), self.mod4_canvas_frame, title='After Missing Value 
Treatment (Head)')
 except Exception as e: messagebox.showerror('Treatment Error', str(e))
 def module4_normalize(self):
 if self.mod4_df is None: messagebox.showwarning('No data', 'Load dataset first'); return 
 cols = simpledialog.askstring('Columns', 'Enter numeric columns to normalize (comma-separated, leave blank for 
all numeric):')
 if not cols:
 cols = numeric_columns(self.mod4_df)
 else:
 cols = [c.strip() for c in cols.split(',') if c.strip() in self.mod4_df.columns]
 
 if not cols: messagebox.showwarning('No columns', 'No valid numeric columns found'); return
 
 method = simpledialog.askstring('Method', 'Enter: minmax / standard / robust / normalize', 
initialvalue='minmax')
 try:
 if SKLEARN_AVAILABLE:
 if method == 'minmax':
 self.mod4_df[cols] = MinMaxScaler().fit_transform(self.mod4_df[cols])
 elif method == 'standard':
 self.mod4_df[cols] = StandardScaler().fit_transform(self.mod4_df[cols])
 elif method == 'robust':
 self.mod4_df[cols] = RobustScaler().fit_transform(self.mod4_df[cols])
 elif method == 'normalize':
 self.mod4_df[cols] = Normalizer().fit_transform(self.mod4_df[cols])
 else:
 messagebox.showwarning('Invalid Method', 'Scikit-learn method not recognized. Using simple minmax.')
 method = 'simple_minmax'
 
 if method == 'simple_minmax':
 for c in cols:
 s = self.mod4_df[c]
 rng = s.max() - s.min()
 if rng != 0: self.mod4_df[c] = (s - s.min()) / rng
 
 self.mod4_status.config(text=f'Normalized {cols} using {method}')
 self._show_table_in_frame(self.mod4_df, self.mod4_canvas_frame, title='After normalization')
 except Exception as e: messagebox.showerror('Normalize error', str(e))
 def module4_save(self):
 if self.mod4_df is None: messagebox.showwarning('No data', 'Load dataset first'); return
 path = filedialog.asksaveasfilename(defaultextension='.csv', filetypes=[('CSV','*.csv'),('Excel','*.xlsx')])
 if path:
 try:
 if path.endswith('.csv'): self.mod4_df.to_csv(path, index=False)
 else: self.mod4_df.to_excel(path, index=False)
 messagebox.showinfo('Saved', f'Transformed data saved to {path}')
 except Exception as e: messagebox.showerror('Save Error', str(e))
 # ---------------- Module 5 Logic (Advanced Visualization - CRITICAL FIXES) ----------------
 def _make_module5_tab(self):
 frame = ttk.Frame(self.notebook, padding=12, style='Card.TFrame')
 
 header = tk.Label(frame, text='Advanced Visualization (Maps & Time-series)', font=(FONT_FAMILY, 14, 'bold'),
 bg=self.PALETTE['bg'], anchor='w')
 header.pack(fill='x', pady=(0,8))
 container = tk.Frame(frame, bg=self.PALETTE['panel'], padx=12, pady=12)
 container.pack(fill='both', expand=True)
 self.mod5_status = tk.Label(container, text="Status: Load a dataset", bg=self.PALETTE['panel'])
 self.mod5_status.pack(fill='x', pady=(0, 10))
 left = tk.Frame(container, bg=self.PALETTE['panel'])
 left.pack(side='left', fill='y', padx=6)
 # Map visualization buttons (Geospatial)
 map_frame = tk.LabelFrame(left, text='Geospatial Analysis', bg=self.PALETTE['panel'])
 map_frame.pack(fill='x', pady=5, padx=5)
 ttk.Button(map_frame, text='Plot Simple Basemap', command=self.module5_basemap).pack(fill='x', pady=4, 
padx=5)
 ttk.Button(map_frame, text='Plot Data on Map', command=self.module5_plot_data_on_map).pack(fill='x', 
pady=4, padx=5)
 if GEOPANDAS_AVAILABLE:
 ttk.Button(map_frame, text='Coordinate Projection', command=self.module5_projection).pack(fill='x', pady=4, 
padx=5)
 
 # Time-series analysis buttons
 ts_frame = tk.LabelFrame(left, text='Time-series Analysis', bg=self.PALETTE['panel'])
 ts_frame.pack(fill='x', pady=5, padx=5)
 ttk.Button(ts_frame, text='Load Time-series Data', command=self.module5_load_ts).pack(fill='x', pady=4, 
padx=5)
 ttk.Button(ts_frame, text='Line Plot', command=self.module5_line_plot).pack(fill='x', pady=4, padx=5)
 ttk.Button(ts_frame, text='Resample/Aggregate', command=self.module5_resample).pack(fill='x', pady=4, 
padx=5)
 ttk.Button(ts_frame, text='Distribution Plots', command=self.module5_dist_plots).pack(fill='x', pady=4, padx=5)
 
 # --- Time-series Plot with Combobox ---
 search_frame = tk.LabelFrame(left, text='Time-series Plot', bg=self.PALETTE['panel'])
 search_frame.pack(fill='x', pady=5, padx=5)
 nl_queries = [
 'Plot Incidents Count Over Time (Monthly)',
 'Plot Top 10 Counts by State on Map',
 'Plot Incidents Count Over Time (Yearly)',
 'Plot Distribution of Speed',
 'Plot Distribution of Height'
 ]
 
 self.nl_query_var.set(nl_queries[0])
 ttk.Combobox(search_frame, textvariable=self.nl_query_var, values=nl_queries, state='readonly', 
width=30).pack(fill='x', pady=4, padx=5)
 ttk.Button(search_frame, text='Search & Plot Question', command=lambda: 
self.module5_search_and_plot(self.nl_query_var.get())).pack(fill='x', pady=4, padx=5)
 # ---------------------------------------------
 # --- Geospatial Plot Frame (new) ---
 geo_frame = tk.LabelFrame(left, text='Geospatial Plot', bg=self.PALETTE['panel'])
 geo_frame.pack(fill='x', pady=5, padx=5)
 # Questions imported from the PDF (common geospatial tasks)
 geo_queries = [
 'World map - plot all airports',
 'India-only map - plot incidents',
 'Airport colors by state',
 'Map with country/state boundaries + incidents',
 'Map with water bodies filled blue',
 'Whole globe satellite view',
 'Wind speed & direction (barbs)',
 'Mercator projection (global incidents)',
 'Orthographic projection (centered on India)',
 'Cylindrical Equal Area projection'
 ]
 self.geo_query_var = tk.StringVar(value=geo_queries[0])
 ttk.Combobox(geo_frame, textvariable=self.geo_query_var, values=geo_queries, state='readonly', 
width=40).pack(fill='x', pady=4, padx=5)
 ttk.Button(geo_frame, text='Plot', command=lambda: 
self.module5_geospatial_plot(self.geo_query_var.get())).pack(fill='x', pady=4, padx=5)
 # ---------------------------------------------
 self.mod5_canvas_frame = tk.Frame(container, bg=self.PALETTE['panel'])
 self.mod5_canvas_frame.pack(side='left', fill='both', expand=True, padx=6)
 return frame
 # ---------------- Module 5 Logic (Added/Updated) ----------------
 
 def module5_search_and_plot(self, question):
 """Allows the user to ask a natural language question and attempts to generate a plot."""
 if not question: return
 q = question.lower()
 
 # Helper to find column name by partial, case-insensitive match
 def find_column(df, search_term):
 return next((c for c in df.columns if search_term in c.lower().replace('_', '').replace(' ', '')), None)
 # 1. Get Data Source (Prioritize dedicated Module 5 data, then active slot)
 df = None
 if self.mod5_df is not None and not self.mod5_df.empty:
 df = self.mod5_df.copy()
 source_name = "Time-series/Loaded Data"
 elif self.active_idx is not None and self.datasets[self.active_idx] and 'df' in self.datasets[self.active_idx]:
 df = self.datasets[self.active_idx]['df'].copy()
 source_name = f"Active Slot {self.active_idx+1} Data"
 else:
 messagebox.showwarning('No Data', 'Please load time-series data or set an active slot with data first.'); return
 if df is None or df.empty:
 messagebox.showwarning('No Data', 'The selected data source is empty.'); return
 for w in self.mod5_canvas_frame.winfo_children(): w.destroy()
 
 try:
 # 2. Plotting Logic based on Question Keywords
 
 # --- GEOSPATIAL ANALYSIS (MAP PLOTTING) ---
 if 'map' in q or 'state' in q:
 if not BASEMAP_AVAILABLE:
 messagebox.showwarning('Missing Library', 'Basemap library (mpl_toolkits.basemap) is not installed. 
Map plotting is disabled.')
 self.mod5_status.config(text="Status: Basemap not installed")
 self._show_message_in_frame(self.mod5_canvas_frame, 'Basemap library (mpl_toolkits.basemap) is not 
installed.')
 return
 # --- Robust Coordinate Column Detection ---
 cols_map = {c.lower().replace('_', '').replace(' ', ''): c for c in df.columns}
 lat_col_key = next((k for k in cols_map.keys() if 'lat' in k), None)
 lon_col_key = next((k for k in cols_map.keys() if 'lon' in k or 'lng' in k), None)
 
 lat_col = cols_map.get(lat_col_key) if lat_col_key else None
 lon_col = cols_map.get(lon_col_key) if lon_col_key else None
 if lat_col and lon_col:
 self.module5_plot_data_on_map(df=df, lat_col=lat_col, lon_col=lon_col)
 self.mod5_status.config(text=f"Status: Plotted {len(df)} data points on Map.")
 return
 else:
 self.mod5_status.config(text="Status: Map plotting failed - No latitude/longitude columns found.")
 self._show_message_in_frame(self.mod5_canvas_frame, "Map plotting failed. Could not find suitable 
latitude/longitude columns (e.g., 'lat', 'lon', 'latitude').")
 return
 
 # --- TIME-SERIES ANALYSIS ---
 if 'month' in q or 'year' in q or 'time' in q or 'date' in q:
 # Find a date-like column
 date_col = find_column(df, 'date') or find_column(df, 'time') or find_column(df, 'incident')
 if date_col:
 try:
 df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
 # Drop rows where date conversion failed, then set index safely
 df = df.dropna(subset=[date_col])
 df_ts = df.set_index(date_col)
 
 
 if df_ts.empty: raise ValueError("Date conversion resulted in empty dataframe.")
 
 # Aggregation type
 if 'month' in q:
 result = df_ts.resample('ME').size().rename('Count').reset_index()
 plot_title = f'Incidents Count Over Time (Monthly) from {source_name}'
 elif 'year' in q:
 result = df_ts.resample('Y').size().rename('Count').reset_index()
 plot_title = f'Incidents Count Over Time (Yearly) from {source_name}'
 else:
 result = df_ts.resample('Y').size().rename('Count').reset_index() # Default to Yearly
 plot_title = f'Incidents Count Over Time (Yearly - Default) from {source_name}'
 fig, ax = plt.subplots(figsize=(10, 6))
 # Use the actual date column name from the result dataframe for x
 sns.lineplot(data=result, x=result.columns[0], y='Count', ax=ax, color=self.PALETTE['primary'])
 ax.set_title(plot_title); ax.tick_params(axis='x', rotation=45)
 plt.tight_layout()
 
 canvas = FigureCanvasTkAgg(fig, master=self.mod5_canvas_frame)
 canvas.draw(); canvas.get_tk_widget().pack(fill='both', expand=True); self.current_plot_canvas = canvas
 
 self.mod5_status.config(text=f"Status: Plotted Time-series result: {plot_title}")
 return
 except Exception as e:
 self.mod5_status.config(text=f"Status: Time-series plotting failed for: {date_col}")
 self._show_message_in_frame(self.mod5_canvas_frame, f"Time-series plotting failed. Check if column 
'{date_col}' is a valid date column. Error: {str(e)[:50]}...")
 return
 else:
 self.mod5_status.config(text="Status: Time-series plotting failed - No date/time column found.")
 self._show_message_in_frame(self.mod5_canvas_frame, "Time-series plotting failed. Could not find a 
suitable date/time column.")
 return
 
 # --- CATEGORICAL / COUNT PLOTS (if not forced to map) ---
 if 'count' in q or 'by' in q:
 
 # Prioritize 'state', 'airport_name', or any column that is categorical
 target_col = find_column(df, 'state') or find_column(df, 'airport') or find_column(df, 'name') or next((c for c 
in df.columns if is_categorical(df[c]) and df[c].nunique() < 50), None)
 if target_col:
 # Avoid high cardinality bar plots
 counts = df[target_col].value_counts().head(10)
 if not counts.empty:
 fig, ax = plt.subplots(figsize=(10, 6))
 sns.barplot(x=counts.index, y=counts.values, ax=ax, palette='viridis')
 ax.set_title(f'Top {len(counts)} Counts by {target_col} from {source_name}'); ax.set_xlabel(target_col); 
ax.set_ylabel('Count')
 ax.tick_params(axis='x', rotation=45)
 plt.tight_layout()
 
 canvas = FigureCanvasTkAgg(fig, master=self.mod5_canvas_frame)
 canvas.draw(); canvas.get_tk_widget().pack(fill='both', expand=True); self.current_plot_canvas = canvas
 
 self.mod5_status.config(text=f"Status: Plotted Top {len(counts)} Counts by {target_col}")
 return
 
 # --- NUMERIC DISTRIBUTION PLOTS ---
 if 'distribution' in q or 'speed' in q or 'height' in q or 'average' in q:
 target_col = find_column(df, 'speed') or find_column(df, 'height')
 if not target_col:
 num_cols = numeric_columns(df)
 target_col = num_cols[0] if num_cols else None
 
 if target_col:
 fig, ax = plt.subplots(figsize=(10, 6))
 sns.histplot(df[target_col].dropna(), kde=True, ax=ax, color=self.PALETTE['primary'])
 ax.set_title(f'Distribution of {target_col} from {source_name}')
 plt.tight_layout()
 
 canvas = FigureCanvasTkAgg(fig, master=self.mod5_canvas_frame)
 canvas.draw(); canvas.get_tk_widget().pack(fill='both', expand=True); self.current_plot_canvas = canvas
 
 self.mod5_status.config(text=f"Status: Plotted Distribution of {target_col}")
 return
 
 # --- Fallback/Unknown Question ---
 self.mod5_status.config(text=f"Status: Could not interpret question: '{question}'")
 self._show_message_in_frame(self.mod5_canvas_frame, f"Could not generate a plot for the question: 
'{question}'.\nEnsure your data has the required columns (e.g., date, lat/lon, state, speed) for the query.")
 except Exception as e:
 # General fallback for any unhandled plotting exception
 messagebox.showerror('Search Plot Error', f'An unexpected error occurred during plotting: {str(e)}')
 self.mod5_status.config(text=f"Status: Plotting failed with error")
 self._show_message_in_frame(self.mod5_canvas_frame, f"Error processing request: {e}")
 def module5_geospatial_plot(self, question):
 """Interpret a selected geospatial question and plot it using the available data and Basemap.
 Uses reasonable defaults and the existing module5 plotting helpers.
 """
 if not question:
 messagebox.showwarning('No question', 'Please select a geospatial question to plot.'); return
 # Choose dataframe: geospatial slot (1) then active
 df = None
 if self.datasets[1] and 'df' in self.datasets[1] and self.datasets[1]['df'] is not None:
 df = self.datasets[1]['df'].copy(); src = 'Geospatial Slot 2'
 elif self.active_idx is not None and self.datasets[self.active_idx] and 'df' in self.datasets[self.active_idx]:
 df = self.datasets[self.active_idx]['df'].copy(); src = f'Active Slot {self.active_idx+1}'
 else:
 messagebox.showwarning('No data', 'Load a dataset into Geospatial slot or set an active slot'); return
 if df is None or df.empty:
 messagebox.showwarning('Empty', 'Selected data is empty'); return
 q = question.lower()
 # Ensure lat/lon numeric
 if 'latitude' in df.columns and 'longitude' in df.columns:
 df['latitude'] = pd.to_numeric(df['latitude'], errors='coerce')
 df['longitude'] = pd.to_numeric(df['longitude'], errors='coerce')
 df = df.dropna(subset=['latitude','longitude'])
 # Clear canvas
 for w in self.mod5_canvas_frame.winfo_children(): w.destroy()
 try:
 # Map choices
 if 'world' in q:
 # World map
 fig, ax = plt.subplots(figsize=(10,6))
 if not BASEMAP_AVAILABLE:
 messagebox.showwarning('Basemap', 'Basemap not installed'); 
self._show_message_in_frame(self.mod5_canvas_frame, 'Basemap not installed'); return
 m = Basemap(projection='mill', llcrnrlat=-60, urcrnrlat=80, llcrnrlon=-180, urcrnrlon=180, resolution='c', 
ax=ax)
 m.drawcoastlines(); m.drawcountries(); m.fillcontinents(color='lightgray', lake_color='lightblue'); 
m.drawmapboundary(fill_color='lightblue')
 x,y = m(df['longitude'].values, df['latitude'].values)
 m.scatter(x, y, c='red', s=30, marker='o', alpha=0.7, label='Airports')
 ax.set_title('World Map - Airport Incident Locations')
 elif 'india' in q:
 fig, ax = plt.subplots(figsize=(10,8))
 if not BASEMAP_AVAILABLE:
 messagebox.showwarning('Basemap', 'Basemap not installed'); 
self._show_message_in_frame(self.mod5_canvas_frame, 'Basemap not installed'); return
 m = Basemap(projection='merc', llcrnrlat=6, urcrnrlat=38, llcrnrlon=68, urcrnrlon=98, resolution='i', ax=ax)
 m.drawcoastlines(); m.drawcountries(); m.drawstates(); m.fillcontinents(color='lightgray', 
lake_color='lightblue'); m.drawmapboundary(fill_color='lightblue')
 x,y = m(df['longitude'].values, df['latitude'].values)
 m.scatter(x, y, c='red', s=40, marker='o', alpha=0.7, label='Incidents')
 ax.set_title('Incident Locations in India')
 elif 'state' in q or 'colors by state' in q:
 fig, ax = plt.subplots(figsize=(10,8))
 if not BASEMAP_AVAILABLE:
 messagebox.showwarning('Basemap', 'Basemap not installed'); 
self._show_message_in_frame(self.mod5_canvas_frame, 'Basemap not installed'); return
 if 'state' not in df.columns:
 messagebox.showwarning('Missing', "Column 'state' not found in data"); return
 states = df['state'].fillna('Unknown').unique()
 cmap = plt.get_cmap('tab20')
 colors = {s: cmap(i % 20) for i, s in enumerate(states)}
 m = Basemap(projection='merc', llcrnrlat=6, urcrnrlat=38, llcrnrlon=68, urcrnrlon=98, resolution='i', ax=ax)
 m.drawcoastlines(); m.drawcountries(); m.drawstates(); m.fillcontinents(color='lightgray', 
lake_color='lightblue'); m.drawmapboundary(fill_color='lightblue')
 for _, row in df.iterrows():
 lon = row['longitude']; lat = row['latitude']; state = row.get('state', 'Unknown')
 x,y = m(lon, lat)
 m.scatter(x, y, color=colors[state], s=50, marker='o', alpha=0.8)
 # legend
 handles = [plt.Line2D([0],[0], marker='o', color='w', label=str(s), markerfacecolor=colors[s], markersize=8) for 
s in states]
 ax.legend(handles, [str(s) for s in states], bbox_to_anchor=(1.05,1), loc='upper left', fontsize='small')
 ax.set_title('Airport Locations in India Colored by State')
 elif 'water' in q:
 fig, ax = plt.subplots(figsize=(10,8))
 if not BASEMAP_AVAILABLE:
 messagebox.showwarning('Basemap', 'Basemap not installed'); 
self._show_message_in_frame(self.mod5_canvas_frame, 'Basemap not installed'); return
 m = Basemap(projection='lcc', lat_0=20, lon_0=78, llcrnrlat=6, urcrnrlat=38, llcrnrlon=68, urcrnrlon=98, 
resolution='l', ax=ax)
 m.drawcoastlines(); m.drawcountries(); m.fillcontinents(color='lightgreen', lake_color='lightblue'); 
m.drawmapboundary(fill_color='lightblue')
 x,y = m(df['longitude'].values, df['latitude'].values)
 m.scatter(x, y, c='blue', s=40, marker='o', alpha=0.7)
 ax.set_title('Map with Water Bodies Filled in Blue')
 elif 'globe' in q or 'orthographic' in q:
 fig, ax = plt.subplots(figsize=(8,8))
 if not BASEMAP_AVAILABLE:
 messagebox.showwarning('Basemap', 'Basemap not installed'); 
self._show_message_in_frame(self.mod5_canvas_frame, 'Basemap not installed'); return
 if 'orth' in q or 'globe' in q:
 m = Basemap(projection='ortho', lat_0=20, lon_0=78, resolution='l', ax=ax)
 else:
 m = Basemap(projection='ortho', lat_0=0, lon_0=0, resolution='l', ax=ax)
 m.drawcoastlines(); m.drawcountries(); m.fillcontinents(color='lightgreen', lake_color='lightblue'); 
m.drawmapboundary(fill_color='lightblue')
 x,y = m(df['longitude'].values, df['latitude'].values)
 m.scatter(x, y, c='yellow', s=30, marker='o', alpha=0.7)
 ax.set_title('Whole Globe / Orthographic View with Incident Locations')
 elif 'wind' in q or 'barb' in q:
 # Create synthetic wind field around India region if no wind columns exist
 lat_min, lat_max = 6, 38
 lon_min, lon_max = 68, 98
 num_points_lat = 10
 num_points_lon = 10
 lats = np.linspace(lat_min, lat_max, num_points_lat)
 lons = np.linspace(lon_min, lon_max, num_points_lon)
 lon_grid, lat_grid = np.meshgrid(lons, lats)
 np.random.seed(0)
 wind_u = np.random.uniform(-10, 10, size=lon_grid.shape)
 wind_v = np.random.uniform(-10, 10, size=lat_grid.shape)
 fig, ax = plt.subplots(figsize=(12,8))
 m = Basemap(projection='merc', llcrnrlat=lat_min, urcrnrlat=lat_max, llcrnrlon=lon_min, 
urcrnrlon=lon_max, resolution='l', ax=ax)
 x,y = m(lon_grid, lat_grid)
 m.drawcoastlines(); m.drawcountries(); m.fillcontinents(color='lightgreen', lake_color='lightblue')
 m.barbs(x, y, wind_u, wind_v, length=6, linewidth=1)
 ax.set_title('Wind Speed and Direction around Airports')
 elif 'mercator' in q or 'cylindrical' in q or 'cea' in q:
 fig, ax = plt.subplots(figsize=(12,6))
 if 'mercator' in q:
 m = Basemap(projection='merc', llcrnrlat=-60, urcrnrlat=80, llcrnrlon=-180, urcrnrlon=180, resolution='c', 
ax=ax)
 else:
 m = Basemap(projection='cea', llcrnrlat=-60, urcrnrlat=80, llcrnrlon=-180, urcrnrlon=180, resolution='c', 
ax=ax)
 m.drawcoastlines(); m.drawcountries(); m.fillcontinents(color='lightgray', lake_color='lightblue')
 x,y = m(df['longitude'].values, df['latitude'].values)
 m.scatter(x, y, marker='o', color='red', zorder=5)
 ax.set_title('Projection-based Map')
 else:
 # Default fallback: simple scatter on merc
 fig, ax = plt.subplots(figsize=(10,6))
 if BASEMAP_AVAILABLE:
 m = Basemap(projection='merc', llcrnrlat=df['latitude'].min()-1, urcrnrlat=df['latitude'].max()+1, 
llcrnrlon=df['longitude'].min()-1, urcrnrlon=df['longitude'].max()+1, resolution='i', ax=ax)
 m.drawcoastlines(); m.drawcountries(); m.fillcontinents(color='lightgray', lake_color='lightblue')
 x,y = m(df['longitude'].values, df['latitude'].values)
 m.scatter(x, y, marker='o', color='red', zorder=5)
 else:
 ax.scatter(df['longitude'].values, df['latitude'].values, marker='o', color='red')
 ax.set_xlabel('Longitude'); ax.set_ylabel('Latitude')
 ax.set_title('Scatter of Latitude/Longitude')
 plt.tight_layout()
 canvas = FigureCanvasTkAgg(fig, master=self.mod5_canvas_frame)
 canvas.draw(); canvas.get_tk_widget().pack(fill='both', expand=True)
 self.current_plot_canvas = canvas
 self.mod5_status.config(text=f"Status: Plotted geospatial question: {question} ({src})")
 except Exception as e:
 messagebox.showerror('Geo Plot Error', str(e))
 self._show_message_in_frame(self.mod5_canvas_frame, f'Error plotting geospatial question: {e}')
 def module5_basemap(self):
 for w in self.mod5_canvas_frame.winfo_children(): w.destroy()
 
 if not BASEMAP_AVAILABLE:
 messagebox.showwarning('Missing Library', 'Basemap library (mpl_toolkits.basemap) is not installed.')
 self.mod5_status.config(text="Status: Basemap not installed")
 self._show_message_in_frame(self.mod5_canvas_frame, 'Basemap library (mpl_toolkits.basemap) is not 
installed.')
 return
 fig, ax = plt.subplots(figsize=(10, 6))
 try:
 m = Basemap(projection='mill',llcrnrlat=-90,urcrnrlat=90, llcrnrlon=-180,urcrnrlon=180, resolution='c',ax=ax)
 m.drawcoastlines(); m.drawcountries(); plt.title('Simple World Map')
 
 plt.tight_layout()
 canvas = FigureCanvasTkAgg(fig, master=self.mod5_canvas_frame)
 canvas.draw(); canvas.get_tk_widget().pack(fill='both', expand=True)
 self.current_plot_canvas = canvas
 self.mod5_status.config(text="Status: Plotted Simple Basemap.")
 except Exception as e: 
 plt.text(0.5, 0.5, f'Error drawing basemap: {e}', ha='center', va='center')
 messagebox.showerror('Basemap Error', f'Error drawing basemap: {e}')
 self.mod5_status.config(text="Status: Failed to plot Basemap.")
 def module5_plot_data_on_map(self, df=None, lat_col=None, lon_col=None):
 
 # 1. Determine Data Source (Only proceed if df is not provided or is None/empty)
 if df is None or df.empty:
 # Data loading priority check if not called from module5_search_and_plot
 if self.datasets[1] and 'df' in self.datasets[1]:
 df = self.datasets[1]['df'].copy(); self.mod5_status.config(text="Status: Using Geospatial Slot 2 data")
 elif self.active_idx is not None and self.datasets[self.active_idx] and 'df' in self.datasets[self.active_idx]:
 df = self.datasets[self.active_idx]['df'].copy(); self.mod5_status.config(text=f"Status: Using Active Slot 
{self.active_idx+1} data")
 else:
 path = filedialog.askopenfilename(title='Select geospatial dataset (CSV/Excel)', 
filetypes=[('CSV','*.csv'),('Excel','*.xlsx;*.xls')])
 if not path: messagebox.showwarning('No data', 'No dataset selected'); return
 try: df = load_df(path); self.mod5_status.config(text="Status: Using newly loaded data")
 except Exception as e: messagebox.showerror('Load error', str(e)); return
 if df is None or df.empty:
 messagebox.showwarning('No data', 'No dataset loaded or selected for map plot.'); return
 
 # Check for Basemap availability before proceeding
 if not BASEMAP_AVAILABLE:
 messagebox.showwarning('Missing Library', 'Basemap library (mpl_toolkits.basemap) is not installed. Map 
plotting is disabled.')
 self.mod5_status.config(text="Status: Basemap not installed")
 self._show_message_in_frame(self.mod5_canvas_frame, 'Basemap library (mpl_toolkits.basemap) is not 
installed.')
 return
 
 # 2. Determine Coordinates (If not provided, ask the user)
 if not lat_col or not lon_col:
 # --- Robust Coordinate Column Detection ---
 cols_map = {c.lower().replace('_', '').replace(' ', ''): c for c in df.columns}
 lat_col_key = next((k for k in cols_map.keys() if 'lat' in k), None)
 lon_col_key = next((k for k in cols_map.keys() if 'lon' in k or 'lng' in k), None)
 
 lat_col = cols_map.get(lat_col_key) if lat_col_key else None
 lon_col = cols_map.get(lon_col_key) if lon_col_key else None
 
 if not lat_col or not lon_col: 
 messagebox.showwarning('Columns missing', 'Dataset must contain latitude and longitude columns (e.g., lat, 
lon, latitude, longitude).'); return
 
 df2 = df.dropna(subset=[lat_col, lon_col]).copy()
 try:
 # Robust conversion and cleanup
 df2[lat_col] = pd.to_numeric(df2[lat_col], errors='coerce')
 df2[lon_col] = pd.to_numeric(df2[lon_col], errors='coerce')
 df2.dropna(subset=[lat_col, lon_col], inplace=True)
 if df2.empty: messagebox.showwarning('Empty', 'No valid geographic coordinates found after cleanup.'); 
return
 
 for w in self.mod5_canvas_frame.winfo_children(): w.destroy()
 fig, ax = plt.subplots(figsize=(10, 6))
 
 # --- Robust Basemap Initialization ---
 min_lon, max_lon = df2[lon_col].min(), df2[lon_col].max()
 min_lat, max_lat = df2[lat_col].min(), df2[lat_col].max()
 
 # Add a 10% buffer
 lon_buffer = max(0.1, (max_lon - min_lon) * 0.1)
 lat_buffer = max(0.1, (max_lat - min_lat) * 0.1)
 
 # Determine map boundaries (use 'i' for intermediate resolution)
 llcrnrlon = max(min_lon - lon_buffer, -180)
 urcrnrlon = min(max_lon + lon_buffer, 180)
 llcrnrlat = max(min_lat - lat_buffer, -90)
 urcrnrlat = min(max_lat + lat_buffer, 90)
 # Ensure bounds are valid (e.g., max > min) - if not, use a global or large default
 if llcrnrlon >= urcrnrlon or llcrnrlat >= urcrnrlat:
 llcrnrlon, urcrnrlon, llcrnrlat, urcrnrlat = -130, -65, 20, 50 # Default to US if bounds failed
 
 m = Basemap(projection='merc', 
 llcrnrlat=llcrnrlat, urcrnrlat=urcrnrlat,
 llcrnrlon=llcrnrlon, urcrnrlon=urcrnrlon, 
 resolution='i', ax=ax)
 
 m.drawcoastlines(); m.drawstates(); m.drawcountries(); 
 m.drawmapboundary(fill_color='skyblue'); 
 m.fillcontinents(color='coral', lake_color='skyblue')
 
 # Plot the data
 x, y = m(df2[lon_col].values, df2[lat_col].values)
 ax.scatter(x, y, s=15, color=self.PALETTE['primary'], edgecolors='k', alpha=0.7, zorder=10)
 plt.title('Data Points on Map (Basemap)')
 
 plt.tight_layout()
 canvas = FigureCanvasTkAgg(fig, master=self.mod5_canvas_frame)
 canvas.draw()
 canvas.get_tk_widget().pack(fill='both', expand=True)
 self.current_plot_canvas = canvas
 
 except Exception as e: 
 messagebox.showerror('Plot Error', f'An error occurred during map plotting. Check your data and Basemap 
installation/version. Error: {str(e)}')
 self.mod5_status.config(text=f"Status: Map plotting failed with error")
 self._show_message_in_frame(self.mod5_canvas_frame, f'Map Plotting failed. Error: {e}')
 
 def module5_projection(self):
 if not GEOPANDAS_AVAILABLE: messagebox.showwarning('Not Available', 'Geopandas is not installed.'); return
 df = self.datasets[1]['df'] if self.datasets[1] and 'df' in self.datasets[1] else None
 if df is None or df.empty: messagebox.showwarning('No Data', 'Load data into Geospatial Slot (Slot 2) first.'); 
return
 lat_name = simpledialog.askstring('Latitude Col', 'Enter Latitude column name:')
 lon_name = simpledialog.askstring('Longitude Col', 'Enter Longitude column name:')
 if not lat_name or not lon_name: messagebox.showwarning('Missing', 'Need latitude and longitude columns in 
dataset'); return
 try:
 # Need to drop NaN to create valid geometry objects
 gdf = gpd.GeoDataFrame(df.dropna(subset=[lat_name, lon_name]).copy(), 
 geometry=gpd.points_from_xy(df[lon_name], df[lat_name]), 
 crs='EPSG:4326')
 target_epsg = simpledialog.askinteger('EPSG', 'Enter EPSG code to project to (e.g. 3857 - Web Mercator):', 
initialvalue=3857)
 if not target_epsg: return
 g2 = gdf.to_crs(epsg=target_epsg)
 self._show_table_in_frame(pd.DataFrame({'geometry': g2.geometry.astype(str).head(20)}), 
 self.mod5_canvas_frame, title=f'Projected to EPSG:{target_epsg}')
 self.mod5_status.config(text=f'Coordinate Projection successful to EPSG:{target_epsg}')
 except Exception as e: messagebox.showerror('Projection error', str(e))
 def module5_load_ts(self):
 path = filedialog.askopenfilename(title='Select Time-series CSV/Excel', 
filetypes=[('CSV','*.csv'),('Excel','*.xlsx;*.xls')])
 if not path: return
 try:
 self.mod5_df = load_df(path)
 self.mod5_status.config(text=f'Status: Loaded {os.path.basename(path)} for Time-series')
 self._show_table_in_frame(self.mod5_df.head(10), self.mod5_canvas_frame, title='Time-series Data Head')
 except Exception as e: messagebox.showerror('Load error', str(e))
 def module5_line_plot(self):
 if self.mod5_df is None: messagebox.showwarning('No data', 'Load time-series data first'); return 
 df = self.mod5_df.copy()
 date_col = simpledialog.askstring('Date column', 'Enter the column name containing dates:')
 if not date_col or date_col not in df.columns: messagebox.showwarning('Invalid', 'Invalid date column name'); 
return 
 try:
 df[date_col] = pd.to_datetime(df[date_col], errors='coerce'); df.set_index(date_col, inplace=True)
 except Exception as e: messagebox.showerror('Error', str(e)); return 
 numcols = numeric_columns(df)
 if not numcols: messagebox.showwarning('No numeric', 'No numeric columns to plot'); return 
 for w in self.mod5_canvas_frame.winfo_children(): w.destroy()
 fig, ax = plt.subplots(figsize=(10, 6))
 df[numcols].plot(ax=ax, legend=True); ax.set_title(f'Time-series Line Plot (Indexed by {date_col})')
 plt.tight_layout()
 canvas = FigureCanvasTkAgg(fig, master=self.mod5_canvas_frame)
 canvas.draw(); canvas.get_tk_widget().pack(fill='both', expand=True); self.current_plot_canvas = canvas
 def module5_resample(self):
 if self.mod5_df is None: messagebox.showwarning('No data', 'Load time-series data first'); return 
 date_col = simpledialog.askstring('Date column', 'Enter the column name containing dates:')
 if not date_col or date_col not in self.mod5_df.columns: messagebox.showwarning('Invalid', 'Invalid date column 
name'); return 
 interval = simpledialog.askstring('Resample Interval', 'Enter interval (e.g., "D", "W", "M", "Y"):')
 if not interval: return
 method = simpledialog.askstring('Aggregation Method', 'Enter aggregation method (mean, sum, max, min):', 
initialvalue='mean')
 if method not in ['mean', 'sum', 'max', 'min']: messagebox.showwarning('Invalid Method', 'Invalid aggregation 
method.'); return
 try:
 df = self.mod5_df.copy(); df[date_col] = pd.to_datetime(df[date_col], errors='coerce'); df.set_index(date_col, 
inplace=True)
 
 # Use assignment to avoid chained indexing issues
 if method == 'mean': resampled = df.resample(interval).mean()
 elif method == 'sum': resampled = df.resample(interval).sum()
 elif method == 'max': resampled = df.resample(interval).max()
 elif method == 'min': resampled = df.resample(interval).min()
 
 self.mod5_status.config(text=f'Resampled to {interval} using {method}')
 self._show_table_in_frame(resampled.dropna(how='all').head(20), self.mod5_canvas_frame, 
title=f'Resampled Data ({interval} - {method})')
 except Exception as e: messagebox.showerror('Resample Error', str(e))
 def module5_dist_plots(self):
 if self.mod5_df is None: messagebox.showwarning('No data', 'Load time-series data first'); return 
 df = self.mod5_df.copy(); numcols = numeric_columns(df)
 if not numcols: messagebox.showwarning('No numeric', 'No numeric columns'); return 
 for w in self.mod5_canvas_frame.winfo_children(): w.destroy()
 
 # Displaying two plots side-by-side or stacked requires two canvases or a careful subplot layout
 # Let's use two figures and display them one after the other within the frame (stacked)
 
 fig, ax = plt.subplots(figsize=(7,4))
 df[numcols].hist(ax=ax); ax.set_title('Histograms'); plt.tight_layout()
 canvas = FigureCanvasTkAgg(fig, master=self.mod5_canvas_frame)
 canvas.draw(); canvas.get_tk_widget().pack(fill='x')
 
 fig2, ax2 = plt.subplots(figsize=(7,4))
 df[numcols].plot.box(ax=ax2); ax2.set_title('Boxplots'); plt.tight_layout()
 canvas2 = FigureCanvasTkAgg(fig2, master=self.mod5_canvas_frame)
 canvas2.draw(); canvas2.get_tk_widget().pack(fill='x'); 
 self.current_plot_canvas = canvas2 # Keep reference to the last canvas for saving
 # ---------------- Module 6 Logic (UNCHANGED) ----------------
 def _make_module6_tab(self):
 frame = ttk.Frame(self.notebook, padding=12, style='Card.TFrame')
 header = tk.Label(frame, text='Data Transformation & Wrangling', font=(FONT_FAMILY, 14, 'bold'),
 bg=self.PALETTE['bg'], anchor='w')
 header.pack(fill='x', pady=(0,8))
 container = tk.Frame(frame, bg=self.PALETTE['panel'], padx=12, pady=12)
 container.pack(fill='both', expand=True)
 control_frame = tk.Frame(container, bg=self.PALETTE['panel'])
 control_frame.pack(fill='x', pady=5)
 
 ttk.Button(control_frame, text='Load Local Data', command=self.module6_load_local_data).pack(side='left', 
padx=5)
 ttk.Button(control_frame, text='Group & Aggregate', command=self.module6_group_aggregate).pack(side='left', 
padx=5)
 ttk.Button(control_frame, text='Pivot Table', command=self.module6_pivot_table).pack(side='left', padx=5)
 ttk.Button(control_frame, text='Melt (Wide to Long)', command=self.module6_melt_data).pack(side='left', 
padx=5)
 ttk.Button(control_frame, text='Merge Datasets', command=self.module6_merge_datasets).pack(side='left', 
padx=5)
 
 self.mod6_canvas_frame = tk.Frame(container, bg=self.PALETTE['panel'])
 self.mod6_canvas_frame.pack(fill='both', expand=True, pady=10)
 self._show_message_in_frame(self.mod6_canvas_frame, 'Output will appear here.')
 return frame
 def module6_load_local_data(self):
 path = load_file_dialog(self, title='Load dataset for Module 6')
 if not path: return
 try:
 self.df6_local = load_df(path)
 self._show_table_in_frame(self.df6_local.head(10), self.mod6_canvas_frame, title='Local Data Loaded')
 messagebox.showinfo('Loaded', f'Loaded {self.df6_local.shape[0]}x{self.df6_local.shape[1]} to Module 6 local 
storage.')
 except Exception as e: messagebox.showerror('Load error', str(e))
 def module6_group_aggregate(self):
 if self.df6_local is None: messagebox.showerror('Error', 'Please load dataset first'); return
 group_col = simpledialog.askstring('Group Col', 'Enter column to group by:')
 agg_col = simpledialog.askstring('Agg Col', 'Enter column to aggregate (numeric):')
 agg_func = simpledialog.askstring('Agg Function', 'Enter aggregation function (mean, sum, count, max, min):', 
initialvalue='mean')
 if not group_col or not agg_col or agg_col not in self.df6_local.columns or group_col not in 
self.df6_local.columns:
 messagebox.showwarning('Missing', 'Invalid column names.'); return
 if agg_func not in ['mean', 'sum', 'count', 'max', 'min']:
 messagebox.showwarning('Invalid', 'Invalid aggregation function.'); return
 try:
 if agg_func == 'count':
 result = self.df6_local.groupby(group_col)[agg_col].count().reset_index(name='count')
 else:
 if hasattr(self.df6_local.groupby(group_col)[agg_col], agg_func):
 result = getattr(self.df6_local.groupby(group_col)[agg_col], 
agg_func)().reset_index(name=f'{agg_func}_{agg_col}')
 else:
 messagebox.showerror('Error', f"Aggregation function '{agg_func}' not available for selected data.")
 return
 self._show_table_in_frame(result, self.mod6_canvas_frame, title=f"Grouped by {group_col} ({agg_func} of 
{agg_col})")
 except Exception as e: messagebox.showerror('Error', str(e))
 def module6_pivot_table(self):
 if self.df6_local is None: messagebox.showerror('Error', 'Please load dataset first'); return
 index_col = simpledialog.askstring('Index', 'Enter index column:')
 columns_col = simpledialog.askstring('Columns', 'Enter columns column:')
 values_col = simpledialog.askstring('Values', 'Enter values column:')
 agg_func = simpledialog.askstring('Agg Function', 'Enter aggregation function (e.g., mean, sum):', 
initialvalue='mean')
 if not all([index_col, columns_col, values_col]): messagebox.showwarning('Missing', 'All fields required.'); return
 try:
 pivot = self.df6_local.pivot_table(index=index_col, columns=columns_col, values=values_col, 
aggfunc=agg_func)
 # Flatten columns for display if multi-index
 pivot.columns = [f'{c[0]}_{c[1]}' if isinstance(c, tuple) else c for c in pivot.columns]
 pivot = pivot.reset_index()
 self._show_table_in_frame(pivot, self.mod6_canvas_frame, title="Pivot Table Result")
 except Exception as e: messagebox.showerror('Error', str(e))
 def module6_melt_data(self):
 if self.df6_local is None: messagebox.showerror('Error', 'Please load dataset first'); return
 id_vars = simpledialog.askstring('ID Vars', 'Enter ID columns (comma-separated, leave blank for none):')
 value_vars = simpledialog.askstring('Value Vars', 'Enter value columns to melt (comma-separated, leave blank for 
all others):')
 try:
 id_list = [v.strip() for v in id_vars.split(',') if v.strip()] if id_vars else None
 value_list = [v.strip() for v in value_vars.split(',') if v.strip()] if value_vars else None
 melted = pd.melt(self.df6_local, id_vars=id_list, value_vars=value_list, 
 var_name='Variable', value_name='Value')
 self._show_table_in_frame(melted, self.mod6_canvas_frame, title="Melted Data (Wide to Long)")
 except Exception as e: messagebox.showerror('Error', str(e))
 def module6_merge_datasets(self):
 if self.df6_local is None: messagebox.showerror('Error', 'Please load primary dataset first'); return
 path2 = filedialog.askopenfilename(title='Select Secondary Dataset to Merge', 
filetypes=[('CSV','*.csv'),('Excel','*.xlsx;*.xls')])
 if not path2: return
 try: df_right = load_df(path2)
 except Exception as e: messagebox.showerror('Load error', str(e)); return
 left_on = simpledialog.askstring('Left Key', 'Enter column name from the current dataset (left):')
 right_on = simpledialog.askstring('Right Key', 'Enter column name from the new dataset (right):')
 how = simpledialog.askstring('Join Type', 'Enter join type (inner, outer, left, right):', initialvalue='inner')
 if not all([left_on, right_on]): messagebox.showwarning('Missing', 'Need both left and right key columns.'); 
return
 try:
 merged = self.df6_local.merge(df_right, left_on=left_on, right_on=right_on, how=how)
 self._show_table_in_frame(merged, self.mod6_canvas_frame, title="Merged Dataset Result")
 except Exception as e: messagebox.showerror('Error', str(e))
if __name__ == '__main__':
 app = DataExplorerApp()
 app.mainloop()
