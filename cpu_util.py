import pandas as pd
from sqlalchemy import create_engine
import pymysql
import os,sys

engine = create_engine("mysql+pymysql://db_backup:db_backup@localhost:3306/NMAS")

nd_q = "select NodeNumber,NodeId,NodeName,NodeType,DeviceType from NODE_TBL ;"
nd_df1 = pd.read_sql(nd_q,con=engine)
#print(nd_df.head())

cpu_q = "select NodeNumber,CpuName,CpuUtil,TimeStamp from CPU_STATS_TBL;"
cpu_df = pd.read_sql(cpu_q,con=engine)
#print(cpu_df.head())

nd_df = pd.merge(nd_df1,cpu_df,on=['NodeNumber'])

grp_max_util = nd_df.groupby(['NodeNumber','CpuName'])['CpuUtil'].idxmax()
max_util_peak = nd_df.loc[grp_max_util,['NodeNumber','NodeId','NodeName','NodeType','CpuName','CpuUtil','TimeStamp']].rename(columns={'CpuUtil':'Max_CpuUtil','TimeStamp':'Peak_Time'})

avg_cpu = (nd_df.groupby(['NodeNumber','CpuName'])['CpuUtil'].mean().round(2).reset_index(name='Avg_CpuUtil'))

final_df = pd.merge(max_util_peak,avg_cpu,on=['NodeNumber','CpuName'])
final_df = final_df[['NodeId','NodeName','NodeType','CpuName','Max_CpuUtil','Avg_CpuUtil','Peak_Time']]
#print(final_df.head())

# Save separate CSVs for each nodetype
path = "/home/sarvesh/project_for_git/reporting_csv/"
for NodeType, grp in final_df.groupby('NodeType'):
    filename = f"{NodeType}_CPU_Report.csv"
    fullpath = os.path.join(path,filename)
    grp.to_csv(fullpath, index=False)
    print(f"Saved: {filename}")

