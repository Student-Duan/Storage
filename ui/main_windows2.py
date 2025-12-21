import argparse
import os


def remove_blank_lines(file_path: str, backup: bool = True):
    """仅删除Python文件中的空行（含纯空格/制表符行），不处理注释"""
    # 验证文件存在
    if not os.path.exists(file_path):
        print(f"❌ 错误：文件 {file_path} 不存在")
        return

    # 备份原文件
    if backup:
        backup_path = f"{file_path}.bak"
        with open(file_path, "r", encoding="utf-8") as f_src, open(backup_path, "w", encoding="utf-8") as f_bak:
            f_bak.write(f_src.read())
        print(f"✅ 已备份原文件到 {backup_path}")

    # 读取文件，过滤空行
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    # 保留非空行（strip()后不为空的行）
    non_blank_lines = [line for line in lines if line.strip()]

    # 写入处理后的内容
    with open(file_path, "w", encoding="utf-8") as f:
        f.writelines(non_blank_lines)

    print(f"✅ 处理完成！原 {len(lines)} 行 → 保留 {len(non_blank_lines)} 行（仅删除空行）")


def main():
    parser = argparse.ArgumentParser(description="仅删除Python文件中的空行")
    parser.add_argument("file", help="目标Python文件路径（如：main_window.py）")
    parser.add_argument("--no-backup", action="store_true", help="不备份原文件（谨慎使用）")
    args = parser.parse_args()

    remove_blank_lines(args.file, backup=not args.no_backup)


if __name__ == "__main__":
    main()