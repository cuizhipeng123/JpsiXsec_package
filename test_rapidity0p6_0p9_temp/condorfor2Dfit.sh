#!/bin/bash

current_dir=$(pwd)

template_file=DoubleGSplusCBMy_LowpT_2Dfit_rapidity0p6_0p9_pT10p0_10p5
Startjobs=1 # the first job number
Totaljobs=200  # the total number of jobs
EndJob=$((Startjobs + Totaljobs - 1)) # the last job number

# 增加内存限制方法：将condor描述文件的request_memory提升，比如改为2 GB或更高
# 另外，如果还不够，可以申请更高的JobFlavour类型（如"workday"或"longlunch"等），具体可参考站点文档

for i in $(seq ${Startjobs} ${EndJob});
do 
    # output_file=${template_file}_${i}
    output_file=test_${i}
    sed -e "s/${template_file}_SEED/${output_file}/g" \
        -e "s/JOBNUM = 0/JOBNUM = ${i}/g" \
        ./${template_file}_SEED.py > ${output_file}.py


    run_file="Run_${i}.sh"
    cat <<EOL > "$run_file"
#!/bin/bash
echo "==   Load CMSSW environment  =="
source /cvmfs/cms.cern.ch/cmsset_default.sh
export SCRAM_ARCH=el9_amd64_gcc12
scramv1 project CMSSW CMSSW_15_0_13_patch1
cd CMSSW_15_0_13_patch1/src/
eval \`scramv1 runtime -sh\`
cd \${_CONDOR_SCRATCH_DIR}

echo "will do python3 ${output_file}.py"
python3 ${output_file}.py > ${output_file}.log 2>&1
echo "python3 ${output_file}.py done"

EOL
    chmod +x "$run_file"

    # 生成 runOnCondor_NUMBER 文件
    condor_file="runOnCondor_${i}"
    # 将request_memory由1 GB改为2 GB，解决内存超限的问题
    cat <<EOL > "$condor_file"
universe = vanilla
Executable = Run_${i}.sh
Should_Transfer_Files = YES
Transfer_Input_Files = ${output_file}.py, ../merged_root_files_bin0p3/Merged_Jpsi_Skimmed_2022_rapidity0.6_0.9_pT10.0_10.5.root 
WhenToTransferOutput = ON_EXIT
request_memory = 5 GB
+JobFlavour = "tomorrow"

output = condor_treewriter_\$(ClusterId).\$(ProcId).out
error =  condor_treewriter_\$(ClusterId).\$(ProcId).err
log = condor_treewriter_\$(ClusterId).log
Queue 1
EOL
    echo "Submitting ${condor_file}"
    condor_submit ${condor_file}
done
