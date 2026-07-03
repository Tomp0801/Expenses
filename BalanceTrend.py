import numpy as np
import os
from analysis.plot_utils import AdvancedDoubleBarPlot
from categorizing.categorizer import Categorizer
import configparser
import argparse
from categorizing.utils import moving_average

parser = argparse.ArgumentParser(prog="Expense Trend",
                                 description="Plot your expenses over the course of months.")
parser.add_argument("folder", 
                    help="Folder in which csv files with expenses are stored. \
                        Must also contain a config.ini file with parameters for reading the csv files.")
parser.add_argument("-c", "--categorize", action="store_true", 
                    help="With this option, the program will ask you to categorize uncategorized items, otherwise they will be ignored.")
parser.add_argument("-m", "--max-categories", type=int, default=None,
                    help="Maximum number of categories to plot. The categories with most expenses will be chosen.")
parser.add_argument("-o", "--plot-other", action="store_true")
parser.add_argument("-e", "--exclude", nargs="+", default=[])
parser.add_argument("-i", "--include", nargs="+", default=[])
parser.add_argument("-s", "--smoothen", type=int, default=None,
                    help="Smoothen the results when plotting over a window with the given size.")
parser.add_argument("-d", "--depth", type=int, default=1,
                    help="Depth for sub-categories. Higher depth for more fine-grained categories.")


args = parser.parse_args()

top = args.max_categories

config = configparser.ConfigParser()
config.read(os.path.join(args.folder, "config.ini"), encoding="utf-8")
config.read(os.path.join(args.folder, "config.ini"), encoding=config["categorizing"]["encoding"])
cat = Categorizer(args.folder, config["categorizing"], args.depth)

df_pos = cat.get_positive()
t_p, pos = cat.divide_by_months(df_pos)
pos = [_p[cat._config["amount_column"]].sum() for _p in pos]
df_neg = cat.get_negative()
t_n, neg = cat.divide_by_months(df_neg)
neg = [_n[cat._config["amount_column"]].sum() for _n in neg]

plot = AdvancedDoubleBarPlot()

plot.plot(t_p, pos, label="Einnahmen")
plot.plot(t_n, -np.array(neg), label="Ausgaben")

plot.finalize()