import polars as pl
import sys,os 

uri = "mysql://db_backup:db_backup@localhost/NMAS"

nd_q = "select NodeNumber,NodeId,NodeName,NodeType,DeviceType from NODE_TBL ;"
nd_df = pl.read_database_uri(nd_q,uri=uri)

nd_if_q = "select IfID,NodeNumber,IfDescr,IfSpeed,IfAlias from NODEIF_TBL ;"
nd_if_df = pl.read_database_uri(query=nd_if_q, uri=uri,schema_overrides={"IfSpeed": pl.Int32})

vl_q = "select PortID,NodeNumber,IfID,Class from VLANPRT_TBL where Class='B';"
vl_df = pl.read_database_uri(vl_q,uri=uri,schema_overrides={"PortID": pl.UInt32,})

master_df = (
    nd_df
    .join(nd_if_df, on="NodeNumber", how="inner")
    .join(vl_df, on=["NodeNumber", "IfID"], how="inner"))

query = """ SELECT PortID,TxOctets,RcvOctets,Time_1 FROM ROUTERTRAFFIC_VLANPRT_SCALE1_TBL_B_YESTERDAY where (TxOctets!=0 and RcvOctets !=0) """
traff_df = pl.read_database_uri(query=query,uri=uri,schema_overrides={"PortID": pl.UInt32,"TxOctets": pl.UInt64,"RcvOctets": pl.UInt64})

#print(traff_df.schema)
speed_df = (
    master_df
    .group_by("PortID")
    .agg(pl.col("IfSpeed").first())
)

traff_df = traff_df.join(speed_df, on="PortID", how="left")

stats_df = (
    traff_df
    .group_by("PortID")
    .agg([
        pl.col("TxOctets").max().alias("max_out"),
        pl.col("Time_1").sort_by("TxOctets").last().alias("peak_out_time"),
        #pl.col("Time_1").take(pl.col("TxOctets").arg_max()).alias("peak_out_time"),
        pl.col("RcvOctets").max().alias("max_in"),
        pl.col("Time_1").sort_by("RcvOctets").last().alias("peak_in_time"),
        #pl.col("Time_1").take(pl.col("RcvOctets").arg_max()).alias("peak_in_time"),
        pl.col("TxOctets").mean().round(2).alias("avg_out"),
        pl.col("RcvOctets").mean().round(2).alias("avg_in"),
        pl.col("TxOctets").quantile(0.95).alias("p95_out"),
        pl.col("RcvOctets").quantile(0.95).alias("p95_in")
    ])
)

final_df = stats_df.join(speed_df, on="PortID", how="left")

final_report = final_df.with_columns([
    (pl.col("max_out") / pl.col("IfSpeed") * 100).round(2).alias("peak_out_util_pct"),
    (pl.col("max_in") / pl.col("IfSpeed") * 100).round(2).alias("peak_in_util_pct"),

    (pl.col("avg_out") / pl.col("IfSpeed") * 100).round(2).alias("avg_out_util_pct"),
    (pl.col("avg_in") / pl.col("IfSpeed") * 100).round(2).alias("avg_in_util_pct"),
])

final_report = final_report.join(master_df,on="PortID", how="left")

#print(final_report)
#print(final_report.columns)
print(final_report.schema)

path = "/home/sarvesh/project_for_git/reporting_csv/"
for nt in nd_df["NodeType"].unique():
    filename = f"{nt}_Traffic_Report.csv"
    fullpath = os.path.join(path,filename)
    final_report.filter(
        pl.col("NodeType") == nt
    ).select([
        "NodeId","NodeName","NodeType","IfSpeed","IfDescr","IfAlias",
        "max_out","peak_out_time",
        "max_in","peak_in_time",
        "avg_out","avg_in",
        "p95_out","p95_in",
        "peak_out_util_pct","peak_in_util_pct",
        "avg_out_util_pct","avg_in_util_pct"
    ]).write_csv(fullpath)
    print(f"Saved: {filename}")

