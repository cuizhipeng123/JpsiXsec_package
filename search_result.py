import os
import re
import shutil

# ---- 工具函数，和build_fit.py保持一致 ----
def float2str(val):
    return ('%.1f' % val).replace('.', 'p')

def pt_bin_needs_p_format(ptmin, ptmax):
    # 只有这四组用'p'格式
    special_bins = [
        (10.0, 10.5),  
        (10.5, 11.0),  
        (11.0, 11.5),  
        (11.5, 12.0),
    ]
    return (ptmin, ptmax) in special_bins

def get_dirname(ymin, ymax, ptmin, ptmax):
    # 文件夹命名规则: 参照build_fit.py, 10.0~12.0特殊格式
    ypart = f'rapidity{float2str(ymin)}_{float2str(ymax)}'
    if pt_bin_needs_p_format(ptmin, ptmax):
        ptpart = f'pT{float2str(ptmin)}_{float2str(ptmax)}'
    else:
        ptpart = f'pT{int(ptmin)}_{int(ptmax)}'
    return f'test_{ypart}_{ptpart}'

def find_best_job_by_sum_chi2(src_dir):
    """
    在所有 test_XXX.log 文件中，找到 Chi2/Ndof (Mass totalFit) + Chi2/Ndof (Ctau totalFit) 最小的那个job号。
    返回这个job号及其所有输出相关文件。
    """
    mass_pattern = re.compile(r'Chi2/Ndof \(Mass totalFit\):\s*([-\d\.]+)')
    ctau_pattern = re.compile(r'Chi2/Ndof \(Ctau totalFit\):\s*([-\d\.]+)')
    num_pattern = re.compile(r'test_(\d+)\.log')

    sum_chi2 = {}
    log_files = [fn for fn in os.listdir(src_dir) if fn.startswith('test_') and fn.endswith('.log')]

    for log_fn in log_files:
        match = num_pattern.match(log_fn)
        if not match:
            continue
        num = match.group(1)
        log_path = os.path.join(src_dir, log_fn)
        mass_chi2, ctau_chi2 = None, None
        try:
            with open(log_path, "r") as f:
                for line in f:
                    if mass_chi2 is None:
                        m = mass_pattern.search(line)
                        if m:
                            mass_chi2 = float(m.group(1))
                    if ctau_chi2 is None:
                        c = ctau_pattern.search(line)
                        if c:
                            ctau_chi2 = float(c.group(1))
                    if mass_chi2 is not None and ctau_chi2 is not None:
                        break
            if mass_chi2 is not None and ctau_chi2 is not None:
                sum_chi2[num] = mass_chi2 + ctau_chi2
        except Exception as e:
            print(f"读取{log_fn}时出错: {e}")

    best_num = min(sum_chi2, key=sum_chi2.get) if sum_chi2 else None

    def collect_job_outputs(num):
        """收集该job号输出的所有相关文件（png/sh/py/log/out/err）"""
        outfiles = []
        if num is None:
            return outfiles
        # 标准命名图片
        for picpat in [
            f"JpsiMass_{num}.png", f"JpsiMassDetail_{num}.png", f"JpsiMassDist_{num}.png",
            f"JpsiCtau_{num}.png", f"JpsiCtau_{num}_ctauzoom.png"
        ]:
            if os.path.exists(os.path.join(src_dir, picpat)):
                outfiles.append(picpat)
        # 更宽泛匹配: 所有含num且是png的图片
        for fn in os.listdir(src_dir):
            if fn.endswith('.png') and num in fn and fn not in outfiles:
                outfiles.append(fn)
        # 核心脚本和数据
        for postfix in [f'test_{num}.py', f'Run_{num}.sh', f'test_{num}.log']:
            if os.path.exists(os.path.join(src_dir, postfix)):
                outfiles.append(postfix)
        # condor日志类
        for ext in ['out', 'err', 'log']:
            pat = re.compile(rf'condor_.*_{num}\.{ext}$')
            for fn in os.listdir(src_dir):
                if pat.match(fn):
                    outfiles.append(fn)
        # 可能含runOnCondor_xxx
        possible = [f'runOnCondor_{num}']
        for fn in possible:
            if os.path.exists(os.path.join(src_dir, fn)):
                outfiles.append(fn)
        return list(sorted(set(outfiles)))  # 保持唯一
    best_job_files = collect_job_outputs(best_num)
    return best_num, best_job_files

# ===== 主流程设置 =====
rapidity_bins = [
    (0.6, 0.9),
    # 可继续添加更多rapidity区间
]
pT_bins = [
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

root = '.'
save_root = os.path.join('SAVE')
found_infos = []
notfound_dirs = []

# 主循环，查找每个(rapidity, pT)区间对应目录下最优job结果
for rmin, rmax in rapidity_bins:
    for ptmin, ptmax in pT_bins:
        dirname = get_dirname(rmin, rmax, ptmin, ptmax)
        if not os.path.isdir(dirname):
            notfound_dirs.append(dirname)
            continue
        src_dir = dirname
        dst_dir = os.path.join(save_root, dirname)
        os.makedirs(dst_dir, exist_ok=True)

        best_job_num, best_files = find_best_job_by_sum_chi2(src_dir)
        if not best_files:
            notfound_dirs.append(src_dir)
            continue

        for fn in best_files:
            src_fp, dst_fp = os.path.join(src_dir, fn), os.path.join(dst_dir, fn)
            if os.path.exists(src_fp):
                shutil.copy2(src_fp, dst_fp)
                print(f"复制 {fn} 到 {dst_dir}")
            else:
                print(f"{fn} 不存在于 {src_dir}")

        found_infos.append((src_dir, best_job_num))
   

# 结果信息汇总打印
print("\n========== 搜索完成结果汇总 ==========")
if found_infos:
    print("找到最优job的文件夹:")
    for dir_name, job_num in found_infos:
        print(f"  - [{dir_name}] 最优job号: {job_num}")
else:
    print("没有任何文件夹找到最优job的输出.")

if notfound_dirs:
    print("\n未找到最优job输出的文件夹:")
    for dir_name in notfound_dirs:
        print(f"  - {dir_name}")
else:
    print("\n所有目录均找到最优job输出！")