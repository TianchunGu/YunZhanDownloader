# -*- coding: utf-8 -*-
# 最终可执行版本
from PIL import Image
from io import BytesIO
import requests
import re
import os
import warnings
import img2pdf  # 用于合并PDF
import shutil   # 用于删除临时文件夹

# --- 请求头、Session、代理等设置 ---
warnings.simplefilter('ignore', requests.packages.urllib3.exceptions.InsecureRequestWarning)
headers = {'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64; rv:68.0) Gecko/20100101 Firefox/68.0'}
session = requests.session()
proxies = {"http": "http://1227.0.0.1:7890", "https": "http://127.0.0.1:7890"}
# 如果您不使用代理，请将上一行改为 proxies = None

def download_and_save_image(image_url, base_url, page_num, total_pages, temp_dir):
    """下载单个图片并直接保存到临时文件夹，带进度条"""
    if image_url.startswith("http"):
        full_url = image_url
    else:
        full_url = f"{base_url}/files/large/{image_url.lstrip('/')}"
    
    try:
        response = session.get(full_url, headers=headers, proxies=proxies, timeout=30, verify=False)
        response.raise_for_status()
        
        # 简单验证一下是否是有效图片
        with Image.open(BytesIO(response.content)) as img:
            img.verify()

        # 使用格式化的数字命名以保证图片顺序正确 (例如 001, 002, ...)
        filepath = os.path.join(temp_dir, f'page_{page_num:04d}.jpg')
        with open(filepath, 'wb') as f:
            f.write(response.content)

        # 打印进度
        progress = (page_num + 1) / total_pages
        bar_length = 50
        filled_length = int(round(bar_length * progress))
        bar = "#" * filled_length + "-" * (bar_length - filled_length)
        print(f"\r下载进度: [{bar}] {progress:.2%}", end='', flush=True)
        return filepath
    except Exception as e:
        print(f"\n下载图片 {page_num + 1} 失败: {str(e)}")
        return None

def process_book_final(book_url):
    """最终的完整流程：解析、下载、合并、清理"""
    temp_dir = "" # 初始化变量
    try:
        # 1. 解析信息 (这部分已由您验证是成功的)
        response = session.get(book_url, headers=headers, proxies=proxies, timeout=20, verify=False)
        response.raise_for_status()
        base_url = '/'.join(book_url.split('/')[:5])
        config_match = re.search(r'javascript/config\.js\?[^"]+', response.text)
        if not config_match:
            print("错误: 未找到 config.js"); return
        config_url = book_url.rsplit("/", 1)[0] + '/' + config_match.group(0)
        config_response = session.get(config_url, headers=headers, proxies=proxies, timeout=20, verify=False)
        config_text = config_response.text
        title_match = re.search(r'"title":"(.*?)"', config_text)
        if title_match:
            title = re.sub(r'[\\/*?:"<>|]', "", title_match.group(1)).strip()
        else:
            title = "output"
        image_urls = re.findall(r'"n":\["(.*?)"\]', config_text)
        if not image_urls:
            print("错误: 未匹配到图片链接"); return
        
        print(f"开始处理: 《{title}》.pdf / 共 {len(image_urls)} 页")
        
        # 2. 创建临时文件夹
        temp_dir = f"temp_{title}"
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)
        os.makedirs(temp_dir)
        
        # 3. 下载所有图片到临时文件夹
        image_paths = []
        for page_num, image_url in enumerate(image_urls):
            path = download_and_save_image(image_url, base_url, page_num, len(image_urls), temp_dir)
            if path:
                image_paths.append(path)
        
        # 4. 使用 img2pdf 合并
        if image_paths:
            print("\n所有图片下载完成，开始合并为 PDF...")
            output_path = os.path.join(os.getcwd(), f"{title}.pdf")
            
            with open(output_path, "wb") as f:
                f.write(img2pdf.convert(image_paths))
            
            print(f"✅ 全部完成！文件已保存至: {output_path}")
        else:
            print("\n❌ 未能成功下载任何图片，无法生成 PDF")

    except Exception as e:
        print(f"\n处理过程中发生错误: {str(e)}")
    finally:
        # 5. 清理临时文件夹
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)
            print("临时文件已清理。")

if __name__ == '__main__':
    while True:
        book_url = input("输入书本网址 (输入 'q' 退出):\n下载链接：")
        if book_url.lower() == 'q':
            break
        if not book_url.strip():
            continue
        
        process_book_final(book_url)
        
        choice = input("\n是否继续下载其他书本? (y/n): ")
        if choice.lower() != 'y':
            break
            
    print("程序已退出")
