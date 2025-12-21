import logging
from typing import Dict, List, Optional, Union
from dataclasses import dataclass
import json
import math


@dataclass
class RiskFactor:
    """风险因素数据类（补充说明文档）"""
    name: str  # 风险名称（细分等级，如"少量坏块"而非"存在坏块"）
    severity: float  # 0-10，10为最严重
    description: str  # 详细描述（含具体数值范围）
    recommendation: str  # 针对性建议
    weight: float  # 风险权重（0-2，越高越重要，用于评分计算）


class RiskAssessment:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        # 关键SMART属性配置：{核心键名: (兼容键名列表, 权重)}
        self.smart_attr_config = {
            'reallocated_sector_count': (['reallocated_sector_ct', 'reallocated_sectors'], 10),  # 重分配扇区（最高权重）
            'current_pending_sector': (['pending_sectors', 'current_pending'], 8),  # 待重分配扇区
            'offline_uncorrectable': (['uncorrectable_sectors', 'offline_errors'], 10),  # 无法修正扇区
            'power_on_hours': (['power_hours', 'po_hours'], 3),  # 通电时间
            'temperature': (['temp', 'drive_temp', 'temperature_c'], 5),  # 温度（°C）
            'wear_leveling_count': (['wear_count', 'nand_wear'], 7),  # 磨损平衡计数
            'host_writes': (['host_write_bytes', 'host_writes_32mib'], 4),  # 主机写入量
            'nand_writes': (['flash_writes', 'nand_writes_32mib'], 4),  # NAND写入量
            'udma_crc_error_count': (['crc_errors', 'udma_errors'], 6),  # UDMA CRC错误计数
            'power_cycle_count': (['power_cycles', 'cycle_count'], 2)  # 通电次数
        }

    def _get_smart_value(self, smart_data: Dict[str, Union[int, float]], attr_key: str) -> float:
        """
        兼容多键名获取SMART属性值，处理类型异常
        :param smart_data: SMART数据字典
        :param attr_key: 核心键名
        :return: 属性值（默认0.0，确保为数值类型）
        """
        # 获取该属性的所有兼容键名
        compatible_keys = self.smart_attr_config[attr_key][0] + [attr_key]
        for key in compatible_keys:
            if key in smart_data:
                value = smart_data[key]
                # 确保数值类型（处理字符串格式的数值）
                try:
                    return float(value)
                except (ValueError, TypeError):
                    self.logger.warning(f"SMART属性{key}的值{value}不是有效数值，默认设为0")
                    return 0.0
        # 未找到属性，返回默认值
        return 0.0

    def analyze_smart_data(self, smart_data: Optional[Dict[str, Union[int, float]]]) -> List[RiskFactor]:
        """
        优化后：精细识别风险，兼容多键名，风险分档更具体
        """
        risk_factors = []
        if not isinstance(smart_data, dict):
            self.logger.warning("SMART数据为空或格式错误，无风险分析")
            return risk_factors

        # 1. 坏块相关风险（优先级最高）
        reallocated = self._get_smart_value(smart_data, 'reallocated_sector_count')
        pending = self._get_smart_value(smart_data, 'current_pending_sector')
        uncorrectable = self._get_smart_value(smart_data, 'offline_uncorrectable')
        total_bad = reallocated + pending + uncorrectable

        if total_bad > 0:
            # 按坏块数量分档，名称更具体
            if total_bad <= 10:
                risk_name = "少量问题扇区"
                severity = 4.0  # 轻度风险
                desc = f"检测到{total_bad:.0f}个问题扇区（已重分配{reallocated:.0f}个，待重分配{pending:.0f}个，无法修正{uncorrectable:.0f}个），属于轻度风险"
                rec = "定期备份重要数据，每月检查坏块增长情况，暂无需更换设备"
            elif total_bad <= 50:
                risk_name = "较多问题扇区"
                severity = 7.0  # 中度风险
                desc = f"检测到{total_bad:.0f}个问题扇区（已重分配{reallocated:.0f}个，待重分配{pending:.0f}个，无法修正{uncorrectable:.0f}个），属于中度风险"
                rec = "每周备份数据，密切监控坏块增长，考虑在3-6个月内评估更换设备的必要性"
            else:
                risk_name = "大量问题扇区"
                severity = 10.0  # 重度风险
                desc = f"检测到{total_bad:.0f}个问题扇区（已重分配{reallocated:.0f}个，待重分配{pending:.0f}个，无法修正{uncorrectable:.0f}个），属于重度风险"
                rec = "立即备份所有重要数据，停止高负载使用，尽快更换存储设备，避免数据丢失"

            risk_factors.append(RiskFactor(
                name=risk_name,
                severity=severity,
                description=desc,
                recommendation=rec,
                weight=1.2  # 坏块风险权重最高
            ))

        # 2. 温度风险（分档判断）
        temp = self._get_smart_value(smart_data, 'temperature')
        if temp > 45:
            if temp <= 55:
                risk_name = "温度轻度偏高"
                severity = 3.5
                desc = f"设备当前温度{temp:.1f}°C，略高于理想工作温度（35-45°C）"
                rec = "清理设备散热孔灰尘，确保通风良好，避免设备长时间高负载运行"
            elif temp <= 65:
                risk_name = "温度中度偏高"
                severity = 6.5
                desc = f"设备当前温度{temp:.1f}°C，明显高于理想工作温度，长期可能加速老化"
                rec = "改善散热环境（如增加散热风扇、远离热源），降低设备运行负载，定期监控温度变化"
            else:
                risk_name = "温度严重偏高"
                severity = 9.0
                desc = f"设备当前温度{temp:.1f}°C，已达到危险阈值，可能导致数据损坏或设备故障"
                rec = "立即停止使用设备降温，检查散热系统故障，必要时更换散热部件，否则禁止高负载运行"

            risk_factors.append(RiskFactor(
                name=risk_name,
                severity=severity,
                description=desc,
                recommendation=rec,
                weight=0.9
            ))

        # 3. 设备老化风险（通电时间）
        power_on_hours = self._get_smart_value(smart_data, 'power_on_hours')
        years_used = power_on_hours / 8760  # 转换为年
        if years_used > 2:
            if years_used <= 4:
                risk_name = "设备轻度老化"
                severity = 3.0
                desc = f"设备已连续使用{years_used:.1f}年，属于正常老化范围"
                rec = "每季度备份一次全量数据，每年检查SMART状态，无需立即更换"
            elif years_used <= 6:
                risk_name = "设备中度老化"
                severity = 5.5
                desc = f"设备已连续使用{years_used:.1f}年，老化迹象明显，部件可靠性下降"
                rec = "每月备份重要数据，每半年进行一次全面检测，评估2年内更换设备的计划"
            else:
                risk_name = "设备严重老化"
                severity = 8.0
                desc = f"设备已连续使用{years_used:.1f}年，远超设计寿命预期，故障风险较高"
                rec = "每周备份数据，避免存储关键数据，尽快规划设备更换"

            risk_factors.append(RiskFactor(
                name=risk_name,
                severity=severity,
                description=desc,
                recommendation=rec,
                weight=0.7
            ))

        # 4. 写入放大风险（优化判断逻辑）
        host_writes = self._get_smart_value(smart_data, 'host_writes')
        nand_writes = self._get_smart_value(smart_data, 'nand_writes')
        if host_writes > 0 and nand_writes > 0:
            waf = nand_writes / host_writes
            if waf > 2.5:
                if waf <= 4:
                    risk_name = "写入放大轻度偏高"
                    severity = 3.0
                    desc = f"设备写入放大率（WAF）为{waf:.1f}，略高于理想范围（1.0-2.5）"
                    rec = "减少小文件频繁读写操作，开启磁盘缓存优化，避免碎片化写入"
                elif waf <= 6:
                    risk_name = "写入放大中度偏高"
                    severity = 5.0
                    desc = f"设备写入放大率（WAF）为{waf:.1f}，明显偏高，会加速NAND磨损"
                    rec = "优化文件存储结构（合并小文件），使用SSD优化工具，减少不必要的写入操作"
                else:
                    risk_name = "写入放大严重偏高"
                    severity = 7.5
                    desc = f"设备写入放大率（WAF）为{waf:.1f}，严重偏高，大幅缩短设备寿命"
                    rec = "检查文件系统是否兼容SSD，关闭不必要的日志功能，必要时重新分区格式化"

                risk_factors.append(RiskFactor(
                    name=risk_name,
                    severity=severity,
                    description=desc,
                    recommendation=rec,
                    weight=0.8
                ))

        # 5. CRC错误风险（新增，补充常见风险）
        crc_errors = self._get_smart_value(smart_data, 'udma_crc_error_count')
        if crc_errors > 0:
            risk_name = "存在CRC传输错误"
            severity = 5.0
            desc = f"检测到{int(crc_errors)}次UDMA CRC传输错误，可能是数据线、接口或控制器问题"
            rec = "更换SATA/NVMe数据线，检查接口接触是否良好，更新主板芯片组驱动和设备固件"
            risk_factors.append(RiskFactor(
                name=risk_name,
                severity=severity,
                description=desc,
                recommendation=rec,
                weight=0.85
            ))

        return risk_factors

    def calculate_health_score(self, risk_factors: List[RiskFactor]) -> float:
        """
        优化后：引入风险权重，扣分更合理，分数范围保持0-100
        """
        base_score = 100.0
        if not risk_factors:
            return base_score

        for factor in risk_factors:
            # 权重×非线性扣分（严重度越高，扣分增速越快）
            deduction = factor.weight * (factor.severity ** 1.4) * 0.4
            base_score -= deduction
            self.logger.debug(f"风险[{factor.name}]：扣分{deduction:.1f}，剩余分数{base_score:.1f}")

        # 确保分数在0-100区间
        return max(0.0, min(100.0, round(base_score, 1)))

    def get_health_grade(self, health_score: float) -> tuple[str, str]:
        """
        新增：根据健康分数返回直观等级和说明
        :return: (等级名称, 等级说明)
        """
        if health_score >= 90:
            return ("优秀", "设备状态极佳，无明显风险，可正常使用")
        elif health_score >= 75:
            return ("良好", "设备存在轻微风险，不影响正常使用，定期监控即可")
        elif health_score >= 60:
            return ("警告", "设备存在中度风险，需重视备份和监控，必要时采取优化措施")
        else:
            return ("危险", "设备存在严重风险，数据丢失概率高，建议尽快处理或更换")

    def generate_recommendations(self, risk_factors: List[RiskFactor]) -> List[str]:
        """
        优化后：去重、按优先级排序、补充组合建议
        """
        if not risk_factors:
            return [
                "✅ 设备运行状态良好，无明显风险",
                "• 保持定期备份习惯（建议每月一次全量备份）",
                "• 避免设备长时间高负载运行，保持良好散热",
                "• 每年检查一次SMART状态，确保设备健康"
            ]

        # 1. 按"权重×严重度"排序（优先级：重要且严重的风险先显示）
        sorted_factors = sorted(
            risk_factors,
            key=lambda x: x.weight * x.severity,
            reverse=True
        )

        # 2. 提取建议并去重
        recommendations = []
        seen_recs = set()
        for factor in sorted_factors:
            if factor.recommendation not in seen_recs:
                seen_recs.add(factor.recommendation)
                # 前缀添加风险等级标识
                if factor.severity >= 8:
                    recommendations.append(f"🔴 紧急：{factor.recommendation}")
                elif factor.severity >= 5:
                    recommendations.append(f"🟡 重要：{factor.recommendation}")
                else:
                    recommendations.append(f"🔵 建议：{factor.recommendation}")

        # 3. 补充组合建议（如果存在多个风险）
        if len(sorted_factors) >= 2:
            risk_types = {f.name.split(" ")[-1] for f in sorted_factors}
            if "扇区" in risk_types and "温度" in risk_types:
                recommendations.insert(1, "⚠️ 组合风险提示：设备同时存在坏块和温度问题，需优先处理散热，再备份数据")
            elif "扇区" in risk_types and "老化" in risk_types:
                recommendations.insert(1, "⚠️ 组合风险提示：设备已老化且存在坏块，建议直接规划更换，避免数据丢失")

        # 4. 补充通用备份建议（确保必含）
        backup_rec = "• 核心建议：无论设备状态如何，关键数据需至少保留2份备份（本地+异地/云备份）"
        if not any("备份" in rec for rec in recommendations):
            recommendations.append(backup_rec)
        else:
            recommendations.insert(2, backup_rec)

        return recommendations

    def analyze_health_comprehensive(self, smart_data: Optional[Dict[str, Union[int, float]]]) -> Dict[
        str, Union[float, str, List[str], List[RiskFactor]]]:
        """
        新增：一站式综合分析接口，返回完整结果（方便外部调用）
        """
        risk_factors = self.analyze_smart_data(smart_data)
        health_score = self.calculate_health_score(risk_factors)
        health_grade, grade_desc = self.get_health_grade(health_score)
        recommendations = self.generate_recommendations(risk_factors)

        return {
            "health_score": health_score,
            "health_grade": health_grade,
            "grade_description": grade_desc,
            "risk_factors": risk_factors,
            "recommendations": recommendations
        }


# 测试代码（优化后，覆盖更多场景）
# if __name__ == "__main__":
#     logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
#
#     # 测试场景1：存在较多坏块+温度偏高
#     test_smart_data1 = {
#         "reallocated_sector_ct": 25,
#         "current_pending_sector": 8,
#         "offline_uncorrectable": 3,
#         "temperature": 58,
#         "power_on_hours": 32000,
#         "host_writes_32mib": 5000,
#         "nand_writes_32mib": 12000
#     }
#
#     # 测试场景2：状态良好
#     test_smart_data2 = {
#         "reallocated_sector_count": 0,
#         "current_pending_sector": 0,
#         "temperature": 42,
#         "power_on_hours": 8000,
#         "host_writes": 3000,
#         "nand_writes": 3500
#     }
#
#     # 测试场景3：严重风险（大量坏块+高温）
#     test_smart_data3 = {
#         "reallocated_sector_count": 60,
#         "pending_sectors": 20,
#         "offline_errors": 15,
#         "temp": 72,
#         "power_hours": 75000,
#         "udma_crc_error_count": 5
#     }
#
#     analyzer = RiskAssessment()
#     print("=" * 80)
#     print("测试场景1：存在较多坏块+温度偏高")
#     result1 = analyzer.analyze_health_comprehensive(test_smart_data1)
#     print(f"健康分数：{result1['health_score']}/100")
#     print(f"健康等级：{result1['health_grade']} - {result1['grade_description']}")
#     print("\n风险因素：")
#     for i, factor in enumerate(result1['risk_factors'], 1):
#         print(f"{i}. {factor.name}（严重度：{factor.severity:.1f}）")
#         print(f"   描述：{factor.description}")
#     print("\n优化建议：")
#     for i, rec in enumerate(result1['recommendations'], 1):
#         print(f"{i}. {rec}")
#
#     print("\n" + "=" * 80)
#     print("测试场景2：状态良好")
#     result2 = analyzer.analyze_health_comprehensive(test_smart_data2)
#     print(f"健康分数：{result2['health_score']}/100")
#     print(f"健康等级：{result2['health_grade']} - {result2['grade_description']}")
#     print("\n优化建议：")
#     for i, rec in enumerate(result2['recommendations'], 1):
#         print(f"{i}. {rec}")