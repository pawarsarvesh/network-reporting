import pandas as pd
from sqlalchemy import create_engine
import pymysql
import os,sys

engine = create_engine("mysql+pymysql://db_backup:db_backup@localhost:3306/NMAS")

nd_q = "select NodeNumber,NodeId,NodeName,NodeType,DeviceType from NODE_TBL ;"
nd_df1 = pd.read_sql(nd_q,con=engine)
#print(nd_df.head())

temp_q = "select NodeNumber,TempName,TempValue,TimeStamp from TEMP_STATS_TBL;"
temp_df = pd.read_sql(temp_q,con=engine)
#print(cpu_df.head())

nd_df = pd.merge(nd_df1,temp_df,on=['NodeNumber'])

grp_max_util = nd_df.groupby(['NodeNumber','TempName'])['TempValue'].idxmax()
max_util_peak = nd_df.loc[grp_max_util,['NodeNumber','NodeId','NodeName','NodeType','TempName','TempValue','TimeStamp']].rename(columns={'TempValue':'Max_TempValue','TimeStamp':'Peak_Time'})

avg_temp = (nd_df.groupby(['NodeNumber','TempName'])['TempValue'].mean().round(2).reset_index(name='Avg_TempValue'))

final_df = pd.merge(max_util_peak,avg_temp,on=['NodeNumber','TempName'])
final_df = final_df[['NodeId','NodeName','NodeType','TempName','Max_TempValue','Avg_TempValue','Peak_Time']]
#print(final_df.head())

# Save separate CSVs for each nodetype
path = "/home/sarvesh/project_for_git/reporting_csv/"
for NodeType, grp in final_df.groupby('NodeType'):
    filename = f"{NodeType}_TEMP_Report.csv"
    fullpath = os.path.join(path,filename)
    grp.to_csv(fullpath, index=False)
    print(f"Saved: {filename}")

