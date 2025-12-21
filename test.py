import psutil
for p in psutil.disk_partitions(all=True):
    if len(p.mountpoint)>=2 and p.mountpoint[1]==':':
        print(f"盘符：{p.mountpoint[:2]}, 文件系统：{p.fstype}, 容量：{psutil.disk_usage(p.mountpoint).total/(1024**3):.2f}GB")