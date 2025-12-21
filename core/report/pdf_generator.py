import os
import logging
from reportlab.lib.pagesizes import A4, portrait
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


class StorageReport:
    def __init__(self, file_path):
        self.file_path = file_path
        self.logger = logging.getLogger(__name__)
        # 注册中文字体（解决PDF中文显示）
        self._register_chinese_font()
        self.styles = self._build_styles()

    def _register_chinese_font(self):
        """注册中文字体（Windows系统默认存在）"""
        try:
            # 优先注册"微软雅黑"，备用"宋体"
            font_paths = [
                "C:/Windows/Fonts/msyh.ttc",  # 微软雅黑
                "C:/Windows/Fonts/simsun.ttc"  # 宋体
            ]
            for font_path in font_paths:
                if os.path.exists(font_path):
                    if "msyh" in font_path:
                        pdfmetrics.registerFont(TTFont("MicrosoftYaHei", font_path))
                        self.font_name = "MicrosoftYaHei"
                    else:
                        pdfmetrics.registerFont(TTFont("SimSun", font_path))
                        self.font_name = "SimSun"
                    self.logger.info(f"成功注册中文字体：{self.font_name}")
                    return
            self.logger.warning("未找到中文字体，PDF可能无法显示中文")
            self.font_name = "Helvetica"  # 兜底英文
        except Exception as e:
            self.logger.error(f"注册中文字体失败：{str(e)}")
            self.font_name = "Helvetica"

    def _build_styles(self):
        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(name="TitleCN", fontName=self.font_name, fontSize=18, leading=22, spaceAfter=12))
        styles.add(ParagraphStyle(name="H1", fontName=self.font_name, fontSize=14, leading=18, spaceAfter=8, textColor=colors.HexColor("#2c3e50")))
        styles.add(ParagraphStyle(name="H2", fontName=self.font_name, fontSize=12, leading=16, spaceAfter=6, textColor=colors.HexColor("#34495e")))
        styles.add(ParagraphStyle(name="Body", fontName=self.font_name, fontSize=10, leading=14, spaceAfter=4))
        styles.add(ParagraphStyle(name="Small", fontName=self.font_name, fontSize=8, leading=10, textColor=colors.grey))
        return styles

    def _build_table(self, data, col_widths=None, header=True):
        tbl = Table(data, colWidths=col_widths)
        style = [
            ("FONTNAME", (0, 0), (-1, -1), self.font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.grey),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.grey),
        ]
        if header and data:
            style += [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef2f7")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
                ("FONTNAME", (0, 0), (-1, 0), self.font_name),
                ("FONTSIZE", (0, 0), (-1, 0), 10),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
            ]
        tbl.setStyle(TableStyle(style))
        return tbl

    def _health_level(self, score: float):
        if score >= 90:
            return "优秀", colors.green
        if score >= 75:
            return "良好", colors.blue
        if score >= 60:
            return "警告", colors.orange
        return "危险", colors.red

    def generate_report(self, devices_info, detailed_info, seq_results, random_results, health_score, risk_factors):
        """
        生成完整PDF报告（中文排版、表格化呈现，数据均来自真实采集结果）
        """
        try:
            # 确保输出目录存在
            out_dir = os.path.dirname(self.file_path)
            if out_dir and not os.path.exists(out_dir):
                os.makedirs(out_dir, exist_ok=True)

            doc = SimpleDocTemplate(
                self.file_path,
                pagesize=portrait(A4),
                leftMargin=2 * cm,
                rightMargin=2 * cm,
                topMargin=2 * cm,
                bottomMargin=1.5 * cm,
            )

            flow = []
            styles = self.styles

            # 封面与设备概览
            flow.append(Paragraph("存储设备分析报告", styles["TitleCN"]))
            if devices_info:
                dev = devices_info[0]
                overview_data = [
                    ["设备名称", dev.get("name", "--"), "设备类型", dev.get("type", "--")],
                    ["容量", dev.get("capacity", "--"), "检测时间", dev.get("test_time", "--")],
                    ["健康评分", f"{health_score:.1f}/100", "健康等级", self._health_level(health_score)[0]],
                ]
                flow.append(self._build_table(overview_data, col_widths=[3 * cm, 5 * cm, 3 * cm, 5 * cm]))
            flow.append(Spacer(1, 8))

            # 健康状态
            flow.append(Paragraph("一、健康状态", styles["H1"]))
            lvl_name, lvl_color = self._health_level(health_score)
            flow.append(Paragraph(f"综合健康评分：<b>{health_score:.1f}/100</b>（{lvl_name}）", styles["Body"]))

            # 风险因素表
            flow.append(Paragraph("风险因素：", styles["H2"]))
            if risk_factors:
                risk_rows = [["因素", "严重度", "描述", "建议"]]
                for rf in risk_factors:
                    risk_rows.append([rf.name, f"{rf.severity:.1f}", rf.description, rf.recommendation])
                flow.append(self._build_table(risk_rows, col_widths=[3 * cm, 2 * cm, 5 * cm, 5 * cm]))
            else:
                flow.append(Paragraph("未发现风险，设备运行正常。", styles["Body"]))
            flow.append(Spacer(1, 6))

            # 性能测试
            flow.append(Paragraph("二、性能测试结果", styles["H1"]))
            seq_table = [
                ["指标", "读取", "写入"],
                ["速度 (MB/s)", f"{seq_results.get('read_speed', 0.0):.2f}", f"{seq_results.get('write_speed', 0.0):.2f}"],
                ["延迟 (ms)", f"{seq_results.get('read_latency', 0.0):.2f}", f"{seq_results.get('write_latency', 0.0):.2f}"],
                ["IOPS", f"{seq_results.get('read_iops', 0.0):.0f}", f"{seq_results.get('write_iops', 0.0):.0f}"],
            ]
            flow.append(Paragraph("1) 顺序读写", styles["H2"]))
            flow.append(self._build_table(seq_table, col_widths=[4 * cm, 4 * cm, 4 * cm]))

            rand_table = [
                ["指标", "读取", "写入"],
                ["速度 (MB/s)", f"{random_results.get('read_speed', 0.0):.2f}", f"{random_results.get('write_speed', 0.0):.2f}"],
                ["延迟 (ms)", f"{random_results.get('read_latency', 0.0):.2f}", f"{random_results.get('write_latency', 0.0):.2f}"],
                ["IOPS", f"{random_results.get('read_iops', 0.0):.0f}", f"{random_results.get('write_iops', 0.0):.0f}"],
            ]
            flow.append(Paragraph("2) 随机读写", styles["H2"]))
            flow.append(self._build_table(rand_table, col_widths=[4 * cm, 4 * cm, 4 * cm]))
            flow.append(Spacer(1, 6))

            # 维护建议（基于风险因素或健康等级）
            flow.append(Paragraph("三、维护建议", styles["H1"]))
            if risk_factors:
                suggestions = [f"• {rf.recommendation}" for rf in risk_factors if rf.recommendation]
                flow.append(Paragraph("<br/>".join(suggestions) if suggestions else "建议：继续保持良好使用习惯。", styles["Body"]))
            else:
                flow.append(Paragraph("设备状态良好：建议保持良好通风、定期备份数据、关注温度与 SMART 状态。", styles["Body"]))

            # 页脚
            flow.append(Spacer(1, 12))
            flow.append(Paragraph("报告生成工具：StorageAnalyzer v1.1 | 数据均来自实测 SMART / 性能测试结果", styles["Small"]))

            doc.build(flow)
            self.logger.info(f"PDF报告已生成：{self.file_path}")
            return True
        except Exception as e:
            self.logger.error(f"生成PDF报告失败：{str(e)}", exc_info=True)
            if os.path.exists(self.file_path):
                os.remove(self.file_path)
            return False