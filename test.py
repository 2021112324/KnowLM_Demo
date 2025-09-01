import os

def get_all_files(directory):
    """
    递归获取指定目录及其子目录下的所有文件名

    Args:
        directory (str): 目标目录路径

    Returns:
        list: 包含所有文件名的列表
    """
    file_list = []

    # 遍历目录及其子目录
    for root, dirs, files in os.walk(directory):
        for file in files:
            # 过滤掉NBSP字符
            filename = file.replace('\u00A0', '')
            # 只添加非空的文件名
            if filename:
                file_list.append(filename)

    return file_list

def save_files_to_txt(file_list, output_file="test.txt"):
    """
    将文件名列表保存到文本文件中

    Args:
        file_list (list): 文件名列表
        output_file (str): 输出文件名，默认为"test.txt"
    """
    with open(output_file, "w", encoding="utf-8") as f:
        for file in file_list:
            # 写入文件前再次确保过滤NBSP字符
            clean_filename = file.replace('\u00A0', '')
            f.write(clean_filename + "\n")

def main():
    # 获取用户输入的目录路径
    directory = input("请输入要扫描的目录路径（直接回车默认为当前目录）: ").strip()

    # 如果用户没有输入目录，则使用当前目录
    if not directory:
        directory = "."

    # 检查目录是否存在
    if not os.path.exists(directory):
        print(f"错误：目录 '{directory}' 不存在")
        return

    if not os.path.isdir(directory):
        print(f"错误：'{directory}' 不是一个有效的目录")
        return

    # 获取所有文件名
    print("正在扫描目录及其子目录...")
    files = get_all_files(directory)

    # 保存到文件
    save_files_to_txt(files)

    print(f"找到 {len(files)} 个文件，已保存到 test.txt")

if __name__ == "__main__":
    main()
