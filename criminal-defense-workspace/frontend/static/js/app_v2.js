// 刑事辩护工作站 - 主逻辑 v2.0
// 支持多罪名选择和动态表单

const API_BASE_URL = 'http://127.0.0.1:8000';

// 全局状态
let currentCrimeId = 'theft';
let allCrimes = [];

// 页面加载时初始化
document.addEventListener('DOMContentLoaded', async function() {
    console.log('刑事辩护工作站 v2.0 已加载');

    // 加载所有罪名
    await loadAllCrimes();

    // 初始化罪名选择器
    initCrimeSelector();

    // 绑定表单提交事件
    initFormSubmit();

    // 加载默认罪名的表单
    loadCrimeForm(currentCrimeId);
});

// 加载所有罪名
async function loadAllCrimes() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/crimes`);
        const data = await response.json();
        allCrimes = data.crimes;
        console.log(`已加载 ${allCrimes.length} 个罪名`);
    } catch (error) {
        console.error('加载罪名失败:', error);
        alert('加载罪名失败，请确保后端服务已启动');
    }
}

// 初始化罪名选择器
function initCrimeSelector() {
    const crimeSelector = document.getElementById('crimeSelector');
    if (!crimeSelector) return;

    // 清空现有选项
    crimeSelector.innerHTML = '<option value="">-- 请选择罪名 --</option>';

    // 按分类组织罪名
    const categories = {};
    allCrimes.forEach(crime => {
        const category = crime.category || '其他';
        if (!categories[category]) {
            categories[category] = [];
        }
        categories[category].push(crime);
    });

    // 生成分组选项
    Object.keys(categories).sort().forEach(category => {
        const optgroup = document.createElement('optgroup');
        optgroup.label = category;

        categories[category].forEach(crime => {
            const option = document.createElement('option');
            option.value = crime.id;
            option.textContent = crime.name;
            optgroup.appendChild(option);
        });

        crimeSelector.appendChild(optgroup);
    });

    // 设置默认值
    crimeSelector.value = currentCrimeId;

    // 绑定变更事件
    crimeSelector.addEventListener('change', function() {
        currentCrimeId = this.value;
        loadCrimeForm(currentCrimeId);
    });
}

// 加载特定罪名的表单
async function loadCrimeForm(crimeId) {
    if (!crimeId) {
        document.getElementById('dynamicFormArea').innerHTML = '<p class="text-gray-500">请先选择罪名</p>';
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/api/crimes/${crimeId}`);
        const crimeInfo = await response.json();

        // 根据罪名类型生成不同的表单
        renderCrimeForm(crimeId, crimeInfo);
    } catch (error) {
        console.error('加载罪名信息失败:', error);
    }
}

// 渲染罪名表单
function renderCrimeForm(crimeId, crimeInfo) {
    const formArea = document.getElementById('dynamicFormArea');
    let formHTML = '';

    if (crimeId === 'theft') {
        formHTML = renderTheftForm();
    } else if (crimeId === 'dangerous_driving') {
        formHTML = renderDangerousDrivingForm();
    } else {
        formHTML = '<p class="text-gray-500">该罪名的表单正在开发中...</p>';
    }

    formArea.innerHTML = formHTML;
}

// 渲染盗窃罪表单
function renderTheftForm() {
    return `
        <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">
                涉案金额（元）<span class="text-red-500">*</span>
            </label>
            <input type="number" id="crimeAmount" name="crimeAmount" required
                   class="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-blue-900 focus:border-blue-900"
                   placeholder="请输入涉案金额，例如：15000">
            <p class="mt-1 text-xs text-gray-500">盗窃罪的"数额较大"标准为1500元</p>
        </div>

        <div class="mt-6">
            <label class="block text-sm font-medium text-gray-700 mb-3">量刑情节（可多选）</label>
            <div class="space-y-3">
                ${renderFactorCheckboxes('theft')}
            </div>
        </div>
    `;
}

// 渲染危险驾驶罪表单
function renderDangerousDrivingForm() {
    return `
        <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">
                血液酒精含量（mg/100ml）<span class="text-red-500">*</span>
            </label>
            <input type="number" id="alcoholContent" name="alcoholContent" required
                   class="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-blue-900 focus:border-blue-900"
                   placeholder="请输入血液酒精含量，例如：120">
            <p class="mt-1 text-xs text-gray-500">≥80mg/100ml 构成醉酒驾驶</p>
        </div>

        <div class="mt-6">
            <label class="block text-sm font-medium text-gray-700 mb-3">从重情节（可多选）</label>
            <div class="space-y-3">
                <label class="flex items-center p-3 border border-red-200 bg-red-50 rounded-md hover:bg-red-100 cursor-pointer">
                    <input type="checkbox" id="very_high_alcohol" name="aggravating_factors" value="very_high_alcohol"
                           class="h-4 w-4 text-red-900 focus:ring-red-900 border-gray-300 rounded">
                    <div class="ml-3">
                        <span class="text-sm font-medium text-red-900">酒精含量≥200mg/100ml</span>
                        <p class="text-xs text-red-600">一般不适用缓刑</p>
                    </div>
                </label>

                <label class="flex items-center p-3 border border-gray-200 rounded-md hover:bg-gray-50 cursor-pointer">
                    <input type="checkbox" id="no_license" name="aggravating_factors" value="no_license"
                           class="h-4 w-4 text-blue-900 focus:ring-blue-900 border-gray-300 rounded">
                    <div class="ml-3">
                        <span class="text-sm font-medium text-gray-900">无驾驶资格驾驶</span>
                    </div>
                </label>

                <label class="flex items-center p-3 border border-gray-200 rounded-md hover:bg-gray-50 cursor-pointer">
                    <input type="checkbox" id="prior_offense" name="aggravating_factors" value="prior_offense"
                           class="h-4 w-4 text-blue-900 focus:ring-blue-900 border-gray-300 rounded">
                    <div class="ml-3">
                        <span class="text-sm font-medium text-gray-900">曾受刑事或行政处罚</span>
                    </div>
                </label>
            </div>
        </div>

        <div class="mt-6">
            <label class="block text-sm font-medium text-gray-700 mb-3">从轻情节（可多选）</label>
            <div class="space-y-3">
                <label class="flex items-center p-3 border border-green-200 bg-green-50 rounded-md hover:bg-green-100 cursor-pointer">
                    <input type="checkbox" id="low_alcohol" name="mitigating_factors" value="low_alcohol"
                           class="h-4 w-4 text-green-900 focus:ring-green-900 border-gray-300 rounded">
                    <div class="ml-3">
                        <span class="text-sm font-medium text-green-900">酒精含量略超标准（80-120）</span>
                    </div>
                </label>

                <label class="flex items-center p-3 border border-green-200 bg-green-50 rounded-md hover:bg-green-100 cursor-pointer">
                    <input type="checkbox" id="short_distance" name="mitigating_factors" value="short_distance"
                           class="h-4 w-4 text-green-900 focus:ring-green-900 border-gray-300 rounded">
                    <div class="ml-3">
                        <span class="text-sm font-medium text-green-900">驾驶距离很短（挪车）</span>
                    </div>
                </label>

                <label class="flex items-center p-3 border border-green-200 bg-green-50 rounded-md hover:bg-green-100 cursor-pointer">
                    <input type="checkbox" id="no_accident" name="mitigating_factors" value="no_accident"
                           class="h-4 w-4 text-green-900 focus:ring-green-900 border-gray-300 rounded">
                    <div class="ml-3">
                        <span class="text-sm font-medium text-green-900">未造成交通事故</span>
                    </div>
                </label>
            </div>
        </div>
    `;
}

// 渲染量刑情节复选框（通用）
function renderFactorCheckboxes(crimeId) {
    // 这里可以根据通用情节配置生成
    // 简化版本：硬编码常见情节
    if (crimeId === 'theft') {
        return `
            <label class="flex items-center p-3 border border-green-200 bg-green-50 rounded-md hover:bg-green-100 cursor-pointer">
                <input type="checkbox" id="surrender" name="mitigating_factors" value="surrender"
                       class="h-4 w-4 text-green-900 focus:ring-green-900 border-gray-300 rounded">
                <div class="ml-3">
                    <span class="text-sm font-medium text-green-900">自首</span>
                    <p class="text-xs text-green-600">减少20-40%</p>
                </div>
            </label>

            <label class="flex items-center p-3 border border-green-200 bg-green-50 rounded-md hover:bg-green-100 cursor-pointer">
                <input type="checkbox" id="plea_guilty" name="mitigating_factors" value="plea_guilty"
                       class="h-4 w-4 text-green-900 focus:ring-green-900 border-gray-300 rounded">
                <div class="ml-3">
                    <span class="text-sm font-medium text-green-900">认罪认罚</span>
                    <p class="text-xs text-green-600">减少10-30%</p>
                </div>
            </label>

            <label class="flex items-center p-3 border border-green-200 bg-green-50 rounded-md hover:bg-green-100 cursor-pointer">
                <input type="checkbox" id="return_stolen" name="mitigating_factors" value="return_stolen"
                       class="h-4 w-4 text-green-900 focus:ring-green-900 border-gray-300 rounded">
                <div class="ml-3">
                    <span class="text-sm font-medium text-green-900">退赃退赔</span>
                    <p class="text-xs text-green-600">减少10-30%</p>
                </div>
            </label>

            <label class="flex items-center p-3 border border-green-200 bg-green-50 rounded-md hover:bg-green-100 cursor-pointer">
                <input type="checkbox" id="compensation" name="mitigating_factors" value="compensation"
                       class="h-4 w-4 text-green-900 focus:ring-green-900 border-gray-300 rounded">
                <div class="ml-3">
                    <span class="text-sm font-medium text-green-900">赔偿谅解</span>
                    <p class="text-xs text-green-600">减少20-40%</p>
                </div>
            </label>

            <label class="flex items-center p-3 border border-red-200 bg-red-50 rounded-md hover:bg-red-100 cursor-pointer">
                <input type="checkbox" id="recidivist" name="aggravating_factors" value="recidivist"
                       class="h-4 w-4 text-red-900 focus:ring-red-900 border-gray-300 rounded">
                <div class="ml-3">
                    <span class="text-sm font-medium text-red-900">累犯</span>
                    <p class="text-xs text-red-600">增加10-40%（不适用缓刑）</p>
                </div>
            </label>
        `;
    }
    return '';
}

// 初始化表单提交
function initFormSubmit() {
    const form = document.getElementById('sentencingForm');
    if (!form) return;

    form.addEventListener('submit', async function(e) {
        e.preventDefault();

        // 显示加载状态
        document.getElementById('emptyState').classList.add('hidden');
        document.getElementById('resultContainer').classList.add('hidden');
        document.getElementById('loadingState').classList.remove('hidden');

        try {
            // 构建请求数据
            const requestData = buildRequestData();

            const response = await fetch(`${API_BASE_URL}/api/sentencing/calculate`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(requestData)
            });

            if (!response.ok) {
                throw new Error('计算请求失败');
            }

            const result = await response.json();

            // 显示结果
            displayResult(result);

        } catch (error) {
            console.error('计算错误:', error);
            document.getElementById('loadingState').classList.add('hidden');
            alert('计算失败：' + error.message + '\n请确保后端服务已启动（python backend/app_v2.py）');
        }
    });
}

// 构建请求数据
function buildRequestData() {
    const caseData = {
        mitigating_factors: [],
        aggravating_factors: []
    };

    if (currentCrimeId === 'theft') {
        caseData.crime_amount = parseFloat(document.getElementById('crimeAmount').value) || 0;

        // 收集从轻情节
        if (document.getElementById('surrender')?.checked) {
            caseData.mitigating_factors.push({id: 'surrender', subtype: 'surrender_after_detected'});
        }
        if (document.getElementById('plea_guilty')?.checked) {
            caseData.mitigating_factors.push({id: 'plea_guilty', subtype: 'plea_guilty_early'});
        }
        if (document.getElementById('return_stolen')?.checked) {
            caseData.mitigating_factors.push({id: 'return_stolen', subtype: 'return_full_no_loss'});
        }
        if (document.getElementById('compensation')?.checked) {
            caseData.mitigating_factors.push({id: 'compensation', subtype: 'compensation_with_forgiveness'});
        }

        // 收集从重情节
        if (document.getElementById('recidivist')?.checked) {
            caseData.aggravating_factors.push({id: 'recidivist'});
        }
    } else if (currentCrimeId === 'dangerous_driving') {
        caseData.alcohol_content = parseFloat(document.getElementById('alcoholContent').value) || 0;

        // 收集从重情节
        if (document.getElementById('very_high_alcohol')?.checked) {
            caseData.aggravating_factors.push({id: 'very_high_alcohol'});
        }
        if (document.getElementById('no_license')?.checked) {
            caseData.aggravating_factors.push({id: 'no_license'});
        }
        if (document.getElementById('prior_offense')?.checked) {
            caseData.aggravating_factors.push({id: 'prior_offense'});
        }

        // 收集从轻情节
        if (document.getElementById('low_alcohol')?.checked) {
            caseData.mitigating_factors.push({id: 'low_alcohol'});
        }
        if (document.getElementById('short_distance')?.checked) {
            caseData.mitigating_factors.push({id: 'short_distance'});
        }
        if (document.getElementById('no_accident')?.checked) {
            caseData.mitigating_factors.push({id: 'no_accident'});
        }
    }

    return {
        crime_id: currentCrimeId,
        case_data: caseData,
        province: "江西省"
    };
}

// 显示结果
function displayResult(result) {
    // 更新结果区域
    document.getElementById('crimeNameDisplay').textContent = result.crime_name;
    document.getElementById('baseSentence').textContent = result.base_sentence;
    document.getElementById('adjustedSentence').textContent = result.adjusted_sentence;
    document.getElementById('fineRange').textContent = result.fine_range;

    // 缓刑可能性
    const probationElement = document.getElementById('probationPossibility');
    if (probationElement) {
        probationElement.textContent = result.probation_possibility;
    }

    // 法律依据
    const legalBasisHtml = result.legal_basis.map(basis =>
        `<p class="text-sm text-gray-700">• ${basis}</p>`
    ).join('');
    document.getElementById('legalBasis').innerHTML = legalBasisHtml;

    // 计算过程
    document.getElementById('calculationProcess').textContent = result.calculation_process;

    // 隐藏加载状态，显示结果
    document.getElementById('loadingState').classList.add('hidden');
    document.getElementById('resultContainer').classList.remove('hidden');
}
