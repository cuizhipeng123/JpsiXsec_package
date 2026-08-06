import os
import subprocess

# 指定rapidity和pt的区间
rapidity_bins = [
    # (0.0, 0.3),
    # (0.3, 0.6),
    (0.6, 0.9),
    # (0.9, 1.2),
]

pt_bins = [
    (10.0, 10.5),  
    (10.5, 11.0),  
    (11.0, 11.5),  
    (11.5, 12.0),
    (12.0, 13.0),
    (13.0, 14.0),
    (14.0, 15.0),
    (15.0, 16.0),
    (16.0, 17.0),
    (17.0, 18.0),
    (18.0, 19.0),
    (19.0, 20.0),
    (20.0, 21.0),
    (21.0, 22.0),
    (22.0, 23.0),
    (23.0, 24.0),
    (24.0, 25.0),
    (25.0, 26.0),
    (26.0, 27.0),
    (27.0, 28.0),
    (28.0, 29.0),
    (29.0, 30.0),
    (30.0, 32.0),
    (32.0, 34.0),
    (34.0, 36.0),
    (36.0, 38.0),
    (38.0, 42.0),
    (42.0, 46.0),
    (46.0, 50.0),
    (50.0, 60.0),
    (60.0, 75.0),
    (75.0, 95.0),
    (95.0, 120.0),
]

def float_to_str_short(f):
    # 转换float到字符串, 使用 'p' 替换小数点，0.0 -> 0p0，0.3 -> 0p3，32.0 -> 32p0
    s = str(float(f))
    return s.replace('.', 'p')

def int_or_short_str(f):
    # 判断是不是整数，如果是整数就用int显示，否则float_to_str_short
    if float(f).is_integer():
        return str(int(f))
    else:
        return float_to_str_short(f)

def pt_bin_needs_p_format(ptmin, ptmax):
    # (10.0,10.5)-(11.5,12.0)用 p 格式，其它用整数格式
    special_bins = [
        (10.0, 10.5),
        (10.5, 11.0),
        (11.0, 11.5),
        (11.5, 12.0),
    ]
    return (ptmin, ptmax) in special_bins

for ymin, ymax in rapidity_bins:
    for ptmin, ptmax in pt_bins:
        rapidity_str = f"{float_to_str_short(ymin)}_{float_to_str_short(ymax)}"
        if pt_bin_needs_p_format(ptmin, ptmax):
            pt_str = f"{float_to_str_short(ptmin)}_{float_to_str_short(ptmax)}"
        else:
            pt_str = f"{int_or_short_str(ptmin)}_{int_or_short_str(ptmax)}"
        folder_name = f"test_rapidity{rapidity_str}_pT{pt_str}"
        if not os.path.exists(folder_name):
            print(f"目录不存在: {folder_name}，跳过。")
            continue
        print(f"进入目录: {folder_name}")
        try:
            os.chdir(folder_name)
            cmd = "source condorfor2Dfit.sh"
            subprocess.run(['bash', '-c', cmd], check=True)
        except Exception as e:
            print(f"运行 {cmd} 时出错: {e}")
        finally:
            os.chdir("../")