import os
import shutil

# 定义rapidity和pT的bin
rapidity_bins = [
    # (0.0, 0.3),
    # (0.3, 0.6),
    (0.6, 0.9),
    # (0.9, 1.2),
]

# pt_bins分组: (10.0, 10.5)-(11.5, 12.0) 用“p”格式，其它用“_”格式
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

# 注意这里设置模板文件夹的名字（要和你实际的模板一致）
template_dir = 'test_rapidity0p6_0p9_temp'

def float2disp(val):
    return '%.1f' % val

def float2str(val):
    return ('%.1f' % val).replace('.', 'p')

def pt_bin_needs_p_format(ptmin, ptmax):
    # 对于(10.0,10.5)到(11.5,12.0)用p格式，其它用下划线（整数格式）
    special_bins = [
        (10.0, 10.5),  
        (10.5, 11.0),  
        (11.0, 11.5),  
        (11.5, 12.0),
    ]
    return (ptmin, ptmax) in special_bins

def get_dirname(ymin, ymax, ptmin, ptmax):
    # 文件名格式要求区分
    if pt_bin_needs_p_format(ptmin, ptmax):
        # 用p格式
        pt_part = f'pT{float2str(ptmin)}_{float2str(ptmax)}'
    else:
        # 用下划线整数格式
        pt_part = f'pT{int(ptmin)}_{int(ptmax)}'
    return f'test_rapidity{float2str(ymin)}_{float2str(ymax)}_{pt_part}'

def get_py_filename(ymin, ymax, ptmin, ptmax):
    return f'DoubleGSplusCBMy_LowpT_2Dfit_rapidity{float2str(ymin)}_{float2str(ymax)}_pT{float2str(ptmin)}_{float2str(ptmax)}_SEED.py'

def get_root_filename(ymin, ymax, ptmin, ptmax):
    return f'Merged_Jpsi_Skimmed_2022_rapidity{float2disp(ymin)}_{float2disp(ymax)}_pT{float2disp(ptmin)}_{float2disp(ptmax)}.root'

def get_template_file_basename(ymin, ymax, ptmin, ptmax):
    # 用于 template_file=xxx 行的替换
    return f'DoubleGSplusCBMy_LowpT_2Dfit_rapidity{float2str(ymin)}_{float2str(ymax)}_pT{float2str(ptmin)}_{float2str(ptmax)}'

def get_replacement_dict(ymin, ymax, ptmin, ptmax):
    rapidity0 = rapidity_bins[0]
    pt0 = (10.0, 10.5)
    old_root = f'Merged_Jpsi_Skimmed_2022_rapidity{float2disp(rapidity0[0])}_{float2disp(rapidity0[1])}_pT{float2disp(pt0[0])}_{float2disp(pt0[1])}.root'
    new_root = get_root_filename(ymin, ymax, ptmin, ptmax)

    old_rapidity = f'rapidity{float2str(rapidity0[0])}_{float2str(rapidity0[1])}'
    old_pt_int = f'pT{int(pt0[0])}_{int(pt0[1])}'
    old_pt_float = f'pT{float2str(pt0[0])}_{float2str(pt0[1])}'
    new_rapidity = f'rapidity{float2str(ymin)}_{float2str(ymax)}'
    new_pt_int = f'pT{int(ptmin)}_{int(ptmax)}'
    new_pt_float = f'pT{float2str(ptmin)}_{float2str(ptmax)}'

    # 下面增加 template_file 字符串的替换:
    old_template_file = f'DoubleGSplusCBMy_LowpT_2Dfit_rapidity{float2str(rapidity0[0])}_{float2str(rapidity0[1])}_pT{float2str(pt0[0])}_{float2str(pt0[1])}'
    new_template_file = get_template_file_basename(ymin, ymax, ptmin, ptmax)

    old_str = {
        old_root: old_root,
        old_rapidity: old_rapidity,
        old_pt_int: old_pt_int,
        old_pt_float: old_pt_float,
        old_template_file: old_template_file,
    }
    new_str = {
        old_root: new_root,
        old_rapidity: new_rapidity,
        new_pt_int: new_pt_int,
        new_pt_float: new_pt_float,
        old_template_file: new_template_file,
    }
    return old_str, new_str

def replace_in_file(filepath, replacements):
    with open(filepath, 'r') as f:
        content = f.read()
    for old, new in replacements.items():
        content = content.replace(old, new)
    with open(filepath, 'w') as f:
        f.write(content)

def copy_and_patch(ymin, ymax, ptmin, ptmax):
    target_dir = get_dirname(ymin, ymax, ptmin, ptmax)
    if os.path.exists(target_dir):
        print(f"{target_dir} already exists, removing and regenerating...")
        shutil.rmtree(target_dir)
    shutil.copytree(template_dir, target_dir)
    old_str, new_str = get_replacement_dict(ymin, ymax, ptmin, ptmax)

    # 注意模板py文件名必须按p格式
    template_rapidity = rapidity_bins[0]
    pyfilename_template = get_py_filename(template_rapidity[0], template_rapidity[1], 10.0, 10.5)
    shfile = os.path.join(target_dir, 'condorfor2Dfit.sh')
    pyfile = os.path.join(target_dir, pyfilename_template)
    pyfilename_new = get_py_filename(ymin, ymax, ptmin, ptmax)
    pyfile_new = os.path.join(target_dir, pyfilename_new)

    if os.path.isfile(pyfile):
        os.rename(pyfile, pyfile_new)
    else:
        print(f"Warning: {pyfile} 不存在！")
    if os.path.isfile(shfile):
        # 统一对所有替换做一次
        replace_in_file(shfile, old_str)
        replace_in_file(shfile, new_str)
    else:
        print(f"Warning: {shfile} 不存在！")
    if os.path.isfile(pyfile_new):
        replace_in_file(pyfile_new, old_str)
        replace_in_file(pyfile_new, new_str)
    else:
        print(f"Warning: {pyfile_new} 不存在！")

if __name__ == '__main__':
    for (ymin, ymax) in rapidity_bins:
        for (ptmin, ptmax) in pt_bins:
            copy_and_patch(ymin, ymax, ptmin, ptmax)

    print("All test_rapidity*_*_pT*_* 文件夹都已建立并改名、脚本已批量替换。")