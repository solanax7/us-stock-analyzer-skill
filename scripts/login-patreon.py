"""
Patreon 首次登录脚本（有图形界面）
运行此脚本，手动登录一次，cookies会自动保存到 USER_DATA_DIR
之后就可以 headless 模式运行 fetch.py 了
"""
from playwright.sync_api import sync_playwright

USER_DATA_DIR = "C:/Users/Administrator/.workbuddy/playwright-profile"

print("=== Patreon 首次登录 ===")
print(f"USER_DATA_DIR: {USER_DATA_DIR}")
print()
print("步骤：")
print("1. 浏览器会自动打开")
print("2. 在浏览器中手动登录 Patreon")
print("3. 登录完成后，关闭浏览器窗口")
print("4. Cookies会自动保存")
print()

input("按 Enter 开始...")

with sync_playwright() as p:
    print("正在启动浏览器（有图形界面）...")
    context = p.chromium.launch_persistent_context(
        USER_DATA_DIR,
        headless=False,  # 显示浏览器窗口
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    )
    page = context.pages[0] if context.pages else context.new_page()
    
    print("正在打开 Patreon 登录页...")
    page.goto("https://www.patreon.com/login", wait_until="domcontentloaded", timeout=60000)
    
    print()
    print("✓ 浏览器已打开！")
    print("请在浏览器中手动登录 Patreon...")
    print("登录完成后，关闭浏览器窗口，此脚本会自动退出。")
    print()
    
    # 等待用户关闭浏览器
    try:
        while True:
            import time
            time.sleep(1)
            # 检查浏览器是否还开着
            if not context.pages:
                print("浏览器已关闭，正在保存cookies...")
                break
    except KeyboardInterrupt:
        pass
    finally:
        context.close()
        print("✓ Cookies已保存到: " + USER_DATA_DIR)
        print("现在可以 headless 模式运行 fetch.py 了！")
