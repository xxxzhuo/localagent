"""料号查询与解析工具 - 基于 LangChain Tool"""
import re
from langchain_core.tools import tool


def _extract_brand_code(part_number: str, product_type: str) -> str:
    """根据料号和产品类型提取品牌代码"""
    if product_type == 'NAND FLASH 晶圆':
        if part_number.startswith('MT29'):
            return 'MT29'
        elif any(part_number.startswith(p) for p in ('WBU', 'WY3', 'W1U', 'W3U')):
            return 'SP'
    elif product_type == 'NAND FLASH 颗粒':
        if any(part_number.startswith(p) for p in ('FBN', 'FBC', 'FBM')):
            return 'SP-M'
    elif product_type == 'DDR 颗粒':
        if any(part_number.startswith(p) for p in ('SUM', 'SUU', 'XCB', 'PRM')):
            return 'SP'
    return ''


def _extract_brand_name(part_number: str, product_type: str) -> str:
    """根据料号和产品类型提取品牌名称"""
    if product_type == 'NAND FLASH 晶圆':
        if part_number.startswith('MT29'):
            return '镁光'
        elif any(part_number.startswith(p) for p in ('WBU', 'WY3', 'W1U', 'W3U')):
            return 'SPECTEK'
    elif product_type == 'NAND FLASH 颗粒':
        if any(part_number.startswith(p) for p in ('FBN', 'FBC', 'FBM')):
            return '镁光'
    elif product_type == 'DDR 颗粒':
        if any(part_number.startswith(p) for p in ('SUM', 'SUU')):
            return 'SPECTEK'
        elif any(part_number.startswith(p) for p in ('XCB', 'PRN', 'PRM')):
            return '镁光'
    return '镁光'


def _extract_wafer_model(part_number: str, product_type: str = '') -> str:
    """提取晶圆型号"""
    if len(part_number) < 8:
        return ''
    
    if product_type == 'DDR 颗粒':
        if len(part_number) >= 14:
            substring = part_number[6:14]
            match = re.search(r'([VZY]\d{2}[A-Za-z])', substring)
            if match:
                return match.group(0)
    else:
        substring = part_number[3:8]
        match = re.search(r'([A-Z])(\d{2})([A-Z])', substring)
        if match:
            return match.group(0)
    return ''


def _get_wafer_capacity(wafer_model: str, product_type: str = '') -> str:
    """根据晶圆型号获取晶圆容量"""
    if not wafer_model or len(wafer_model) < 3:
        return '无法识别'
    
    if product_type == 'DDR 颗粒':
        first_char = wafer_model[0]
        third_digit = wafer_model[2]
        
        if first_char == 'V':
            if third_digit == '0':
                return '512MB'
            elif third_digit == '9':
                return '256MB'
            elif third_digit == '8':
                return '128MB'
        
        capacity_map = {
            '1': '1GB', '2': '2GB', '3': '4GB', '4': '8GB',
            '5': '16GB', '6': '32GB', '7': '64GB', '8': '128GB'
        }
        return capacity_map.get(third_digit, '无法识别')
    else:
        third_digit = wafer_model[2]
        capacity_map = {
            '1': '1GB', '2': '2GB', '3': '4GB', '4': '8GB',
            '5': '16GB', '6': '32GB', '7': '64GB', '8': '128GB'
        }
        return capacity_map.get(third_digit, '无法识别')


def _extract_capacity_string(part_number: str) -> tuple:
    """提取容量字符串，返回（容量数字，容量单位，数字）"""
    matches = list(re.finditer(r'(\d+)([MGT])(\d+)', part_number))
    
    if matches:
        best_match = max(matches, key=lambda m: int(m.group(1)))
        capacity_num = int(best_match.group(1))
        capacity_unit = best_match.group(2)
        capacity_digit = int(best_match.group(3))
        if capacity_digit == 0:
            capacity_digit = 1
        return (capacity_num, capacity_unit, capacity_digit)
    
    return (None, None, None)


def _calculate_chip_capacity(capacity_num: int, capacity_unit: str, capacity_digit: int, product_type: str) -> str:
    """计算颗粒容量"""
    if capacity_num is None:
        return '无法识别'
    
    if product_type == 'NAND FLASH 颗粒':
        result = capacity_num * capacity_digit / 8
        if capacity_unit == 'T':
            if result >= 1:
                return f"{int(result)}T"
            elif result > 0:
                return f"{int(result * 1024)}GB"
        elif capacity_unit == 'G':
            if result >= 1024:
                return f"{int(result / 1024)}T"
            elif result >= 1:
                return f"{int(result)}GB"
            else:
                return f"{int(result * 1024)}MB"
        elif capacity_unit == 'M':
            if result >= 1024:
                return f"{int(result / 1024)}GB"
            else:
                return f"{int(result)}MB"
    else:
        result = capacity_num * capacity_digit / 8
        if result >= 1024:
            return f"{int(result / 1024)}T"
        elif result >= 1:
            return f"{int(result)}GB"
        else:
            return f"{int(result * 1024)}MB"
    
    return '无法识别'


def _identify_width(part_number: str, capacity_unit: str, capacity_digit: int, product_type: str) -> str:
    """识别位宽"""
    if product_type == 'NAND FLASH 颗粒':
        if len(part_number) >= 14:
            substring = part_number[10:14]
            if 'H' in substring:
                return 'X1'
            elif 'K' in substring:
                return 'X8'
            elif 'L' in substring:
                return 'X16'
        return '无法识别'
    else:
        width_map = {4: 'X4', 8: 'X8', 16: 'X16', 32: 'X32', 64: 'X64'}
        return width_map.get(capacity_digit, '无法识别')


def _identify_process(wafer_model: str) -> str:
    """识别制程"""
    if not wafer_model:
        return '无法识别'
    first_char = wafer_model[0]
    process_map = {'M': 'SLC', 'L': 'MLC', 'B': 'TLC', 'N': 'QLC'}
    return process_map.get(first_char, '无法识别')


def _identify_ddr_type(wafer_model: str) -> str:
    """根据晶圆型号识别DDR类型"""
    if not wafer_model or len(wafer_model) < 1:
        return ''
    first_char = wafer_model[0]
    ddr_map = {'V': 'DDR3', 'Z': 'DDR4', 'Y': 'DDR5'}
    return ddr_map.get(first_char, '')


def _identify_balls(part_number: str, product_type: str, width: str, ddr_type: str = '') -> str:
    """识别球位"""
    if '-' not in part_number:
        return '无法识别'
    
    parts = part_number.split('-')
    left_part = parts[0]
    
    if len(left_part) < 2:
        return '无法识别'
    
    ball_code = left_part[-2:]
    
    if product_type == 'NAND FLASH 颗粒':
        ball_map = {
            'G1': '272球', 'G2': '272球', 'G3': '272球', 'G5': '272球', 'G6': '272球',
            'M9': '252球', 'G4': '252球', 'G7': '252球', 'G8': '252球',
            'J7': '152球',
            'M4': '132球', 'M5': '132球', 'M6': '132球',
            'J1': '132球', 'J2': '132球', 'J3': '132球', 'J4': '132球', 'J5': '132球', 'J6': '132球'
        }
        if ball_code in ball_map:
            return ball_map[ball_code]
        for key, value in ball_map.items():
            if ball_code.startswith(key[0]):
                return value
        return '132球'
    else:
        if ddr_type == 'DDR3':
            if width in ['X4', 'X8']:
                return '78球'
            elif width == 'X16':
                return '96球'
        elif ddr_type == 'DDR4':
            if width in ['X4', 'X8']:
                return '78球'
            elif width == 'X16':
                return '96球'
        elif ddr_type == 'DDR5':
            if width == 'X8':
                return '82球'
            elif width == 'X16':
                return '102球'
        return '无法识别'


def _identify_grade(part_number: str, product_type: str) -> str:
    """识别良率/等级"""
    if '-' not in part_number:
        return '无法识别'
    
    parts = part_number.split('-')
    if len(parts) < 2:
        return '无法识别'
    
    suffix = parts[-1]
    
    if product_type == 'NAND FLASH 颗粒':
        if 'AS' in suffix or 'AF' in suffix or 'AL' in suffix:
            return '96%'
        elif 'AR' in suffix:
            return '88%'
        elif 'UT' in suffix:
            return '80%'
        elif 'CB' in suffix:
            return '70%'
        elif 'PG' in suffix:
            return '45%'
        return '无法识别'
    
    elif product_type == 'NAND FLASH 晶圆':
        match = re.search(r'E(\d{1,2})|EX', suffix)
        if match:
            if match.group(0) == 'EX':
                return '2%'
            else:
                number = match.group(1)
                grade_map = {
                    '0': '100%', '9': '90%', '8': '80%', '7': '70%',
                    '6': '60%', '5': '50%', '4': '40%', '3': '30%',
                    '2': '20%', '1': '10%'
                }
                if len(number) == 2:
                    return f'{number}%'
                elif len(number) == 1 and number in grade_map:
                    return grade_map[number]
        return '无法识别'
    
    elif product_type == 'DDR 颗粒':
        if 'PG' in suffix:
            return '50%'
        elif 'TP' in suffix:
            return '90%'
        elif 'XCBB' in suffix:
            return '75%'
        elif part_number.startswith('XCB'):
            return '75%'
        elif part_number.startswith('PRN') or part_number.startswith('PRM'):
            return '98%'
        elif part_number.startswith('PR'):
            return '98%'
        return '无法识别'
    
    return '无法识别'


def _identify_frequency(part_number: str, wafer_model: str, ddr_type: str = '') -> str:
    """识别频率"""
    freq_map = {
        'V88': '1600MHz', 'V89': '3200MHz',
        'V00H': '512MB',
        'Z32': '3200MHz', 'Z42': '3200MHz',
        'Y32': '4800MHz'
    }
    if wafer_model in freq_map:
        return freq_map[wafer_model]
    
    if wafer_model and len(wafer_model) >= 3 and wafer_model[0] == 'V':
        third_digit = wafer_model[2]
        if third_digit == '0':
            return '512MB'
        elif third_digit == '9':
            return '3200MHz'
        elif third_digit == '8':
            return '1600MHz'
    
    if '-' in part_number:
        parts = part_number.split('-')
        if len(parts) > 1:
            suffix = parts[-1]
            if len(suffix) >= 3:
                freq_code = suffix[:3]
                if freq_code == '12K':
                    return '1600MHz'
    
    return '无法识别'


def _calculate_layers(chip_capacity_str: str, wafer_capacity_str: str) -> str:
    """计算叠层"""
    def to_gb(capacity_str: str) -> float:
        if '无法识别' in capacity_str:
            return 0
        if 'T' in capacity_str:
            try:
                temp = capacity_str.replace('TB', '').replace('T', '')
                return float(temp) * 1024
            except ValueError:
                return 0
        elif 'G' in capacity_str:
            try:
                temp = capacity_str.replace('GB', '').replace('G', '')
                return float(temp)
            except ValueError:
                return 0
        elif 'M' in capacity_str:
            try:
                temp = capacity_str.replace('MB', '').replace('M', '')
                return float(temp) / 1024
            except ValueError:
                return 0
        return 0
    
    chip_gb = to_gb(chip_capacity_str)
    wafer_gb = to_gb(wafer_capacity_str)
    
    if chip_gb == 0 or wafer_gb == 0:
        return '无法识别'
    
    layers = int(chip_gb / wafer_gb)
    return f"{layers}层"


def _parse_micron_part_number(part_number: str) -> dict:
    """解析镁光/SPECTEK料号"""
    result = {
        'brand_name': '无法识别', 'wafer_model': '无法识别',
        'wafer_capacity': '无法识别', 'chip_capacity': '无法识别',
        'width': '无法识别', 'process': '无法识别',
        'balls': '无法识别', 'grade': '无法识别',
        'layers': '无法识别', 'ddr_type': '', 'details': []
    }
    
    try:
        # 产品类型识别
        product_type = '无法识别'
        if part_number.startswith('MT29'):
            product_type = 'NAND FLASH 晶圆'
            result['details'].append('料号以MT29开头，识别为NAND FLASH晶圆')
        elif any(part_number.startswith(p) for p in ('FBN', 'FBC', 'FBM')):
            product_type = 'NAND FLASH 颗粒'
            result['details'].append('料号以FBN/FBC/FBM开头，识别为NAND FLASH颗粒')
        elif any(part_number.startswith(p) for p in ('SUM', 'SUU', 'XCB', 'PRN', 'PRM')):
            product_type = 'DDR 颗粒'
            result['details'].append('料号以SUM/SUU/XCB/PRN/PRM开头，识别为DDR颗粒')
        elif any(part_number.startswith(p) for p in ('WBU', 'WY3', 'W1U', 'W3U')):
            if len(part_number) > 6:
                product_type = 'NAND FLASH 晶圆'
                result['details'].append('料号以WBU/WY3/W1U/W3U开头，识别为NAND FLASH晶圆')
        
        result['product_type'] = product_type
        result['brand_name'] = _extract_brand_name(part_number, product_type)
        result['wafer_model'] = _extract_wafer_model(part_number, product_type)
        
        if result['wafer_model']:
            if product_type == 'DDR 颗粒':
                result['details'].append(f'晶圆型号：{result["wafer_model"]}（料号左边第7-14个字符）')
            else:
                result['details'].append(f'晶圆型号：{result["wafer_model"]}（料号左边第4-8个字符）')
        
        if product_type == 'DDR 颗粒':
            result['ddr_type'] = _identify_ddr_type(result['wafer_model'])
            if result['ddr_type']:
                result['details'].append(f'DDR类型：{result["ddr_type"]}')
        
        result['wafer_capacity'] = _get_wafer_capacity(result['wafer_model'], product_type)
        if result['wafer_capacity'] != '无法识别':
            result['details'].append(f'晶圆容量：{result["wafer_capacity"]}')
        
        cap_num, cap_unit, cap_digit = _extract_capacity_string(part_number)
        if cap_num is not None:
            result['chip_capacity'] = _calculate_chip_capacity(cap_num, cap_unit, cap_digit, product_type)
            result['details'].append(f'容量字符串：{cap_num}{cap_unit}{cap_digit}，颗粒容量={result["chip_capacity"]}')
        
        result['width'] = _identify_width(part_number, cap_unit, cap_digit, product_type)
        if result['width'] != '无法识别':
            result['details'].append(f'位宽：{result["width"]}')
        
        result['process'] = _identify_process(result['wafer_model'])
        if result['process'] != '无法识别':
            result['details'].append(f'制程：{result["process"]}')
        
        result['balls'] = _identify_balls(part_number, product_type, result['width'], result.get('ddr_type', ''))
        if result['balls'] != '无法识别':
            result['details'].append(f'球位：{result["balls"]}')
        
        result['grade'] = _identify_grade(part_number, product_type)
        if result['grade'] != '无法识别':
            result['details'].append(f'良率/等级：{result["grade"]}')
        
        result['frequency'] = _identify_frequency(part_number, result['wafer_model'])
        
        if result['chip_capacity'] != '无法识别' and result['wafer_capacity'] != '无法识别':
            result['layers'] = _calculate_layers(result['chip_capacity'], result['wafer_capacity'])
            result['details'].append(f'叠层计算：{result["chip_capacity"]}/{result["wafer_capacity"]}={result["layers"]}')
    
    except Exception as e:
        result['details'].append(f'解析过程中出现错误：{str(e)}')
    
    return result


def _parse_samsung_ddr(part_number: str) -> dict:
    """解析三星服务器类 DDR 料号"""
    result = {
        'brand_name': '三星（Samsung）', 'wafer_model': '无法识别',
        'wafer_capacity': '无法识别', 'chip_capacity': '无法识别',
        'width': '无法识别', 'process': '无法识别',
        'balls': '无法识别', 'grade': '无法识别',
        'layers': '无法识别', 'ddr_type': '', 'details': []
    }
    
    try:
        if len(part_number) < 16:
            result['details'].append('料号长度不足，无法按照三星服务器类规则解析')
            return result
        
        result['brand_name'] = '三星（Samsung）'
        result['details'].append('第1个字符是M，识别为三星品牌')
        
        ddr_type_code = part_number[1:4]
        if ddr_type_code == '321':
            result['product_type'] = 'DDR5 服务器内存条'
            result['ddr_type'] = 'DDR5'
            result['details'].append('第2-4个字符321，识别为DDR5服务器类')
        elif ddr_type_code == '393':
            result['product_type'] = 'DDR4 服务器内存条'
            result['ddr_type'] = 'DDR4'
            result['details'].append('第2-4个字符393，识别为DDR4服务器类')
        
        if len(part_number) > 5:
            capacity_map = {
                '2': '16G', '4': '32G', '6': '48G',
                '8': '64G', 'Y': '96G', 'A': '128G', 'B': '256G'
            }
            capacity_char = part_number[5]
            if capacity_char in capacity_map:
                result['chip_capacity'] = capacity_map[capacity_char]
                result['details'].append(f'第6个字符{capacity_char}，容量为{capacity_map[capacity_char]}')
        
        if len(part_number) >= 16:
            freq_code = part_number[14:16]
            freq_map = {
                'RC': '2400MHz', 'TD': '2666MHz', 'VF': '2933MHz',
                'WE': '3200MHz', 'QK': '4800MHz', 'WM': '5600MHz', 'CP': '6400MHz'
            }
            if freq_code in freq_map:
                result['frequency'] = freq_map[freq_code]
                result['details'].append(f'第15-16个字符{freq_code}，频率为{freq_map[freq_code]}')
        
        if len(part_number) > 8:
            width_char = part_number[8]
            if width_char == '0':
                result['width'] = 'X4'
                result['details'].append('第9个字符0，位宽为X4')
            elif width_char == '3':
                result['width'] = 'X8'
                result['details'].append('第9个字符3，位宽为X8')
        
        if result['ddr_type'] and result['width'] != '无法识别':
            result['balls'] = _identify_balls(part_number, 'DDR 颗粒', result['width'], result['ddr_type'])
    
    except Exception as e:
        result['details'].append(f'解析过程中出现错误：{str(e)}')
    
    return result


@tool
def query_part_number(part_number: str) -> str:
    """查询和解析存储芯片料号。用于解析 NAND FLASH、DDR 等存储芯片料号，提供详细的参数信息。
    
    Args:
        part_number: 芯片料号，如 "FBMB47R8T0KLWAEM6-UT"、"SUM1G16Z42BD8TB-PG"
    
    Returns:
        按照表格格式返回料号解析结果
    """
    try:
        # 识别品牌并选择解析规则
        micron_prefixes = ('MT29', 'FBN', 'FBC', 'FBM', 'SUM', 'SUU', 'XCB', 'PRN', 'PRM', 'WBU', 'WY3', 'W1U', 'W3U', 'SP')
        
        if any(part_number.startswith(p) for p in micron_prefixes):
            result = _parse_micron_part_number(part_number)
        elif part_number.startswith('M') and part_number[1:4] in ('321', '393'):
            result = _parse_samsung_ddr(part_number)
        else:
            return f"无法识别的料号格式：{part_number}。请提供镁光或三星品牌的存储芯片料号。"
        
        # 格式化为表格输出
        output_lines = []
        output_lines.append('|品牌名称|晶圆型号|晶圆容量|颗粒容量|位宽|制程|球位|良率|叠代|')
        output_lines.append('|----|----|----|----|----|----|----|----|----|')
        output_lines.append(
            f'|{result["brand_name"]}|{result["wafer_model"]}|{result["wafer_capacity"]}'
            f'|{result["chip_capacity"]}|{result["width"]}|{result["process"]}'
            f'|{result["balls"]}|{result["grade"]}|{result["layers"]}|'
        )
        
        if result['details']:
            output_lines.append("\n解析详情：")
            for detail in result['details']:
                output_lines.append(f"- {detail}")
        
        return '\n'.join(output_lines)
    
    except Exception as e:
        return f"料号解析失败：{str(e)}。请检查料号格式是否正确。"
