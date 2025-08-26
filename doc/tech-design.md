

# **使用 FastAPI 与 pywebview 构建独立桌面应用：一份全面的架构与实现指南**

## **报告导言**

本报告旨在详细阐述一种先进的软件架构范式：将一个功能完备的实时网络服务器封装在一个原生桌面应用外壳中，从而创建一款跨平台、支持离线优先的桌面应用程序。此解决方案的核心是一个多线程模型，它允许一个由 fastapi-amis-admin 强化的 FastAPI 后端，与一个轻量级的 pywebview 原生图形用户界面（GUI）并发运行。我们将深入探讨此架构中的复杂环节，包括进程生命周期管理、离线静态资源的完全本地化、以及跨平台打包策略，最终交付一个满足所有既定需求的、功能强大且易于分发的桌面应用程序。

---

## **第一部分：构建 fastapi-amis-admin 应用后端基础**

本章节的核心目标是构建一个完全自洽的网络应用程序核心，确保其在集成到桌面外壳之前，能够完全摆脱对外部网络连接的依赖。

### **1.1 项目初始化与数据库配置**

一个清晰、逻辑化的项目结构是成功的基础。我们将建立一个目录结构，用以明确分离后端服务、前端包装器以及打包配置。

/my-desktop-app/  
├── backend/  
│   ├── \_\_init\_\_.py  
│   ├── main.py         \# FastAPI 应用、AdminSite 实例、离线补丁  
│   └── models.py       \# SQLModel 模型定义  
├──...  
└── amisadmin.db        \# 本地 SQLite 数据库文件

应用程序将采用 SQLModel 作为其对象关系映射（ORM）工具，这是 fastapi-amis-admin 框架的首选依赖项 1。

SQLModel 巧妙地结合了 SQLAlchemy 和 Pydantic 的优点，为数据模型定义和验证提供了强大的支持。

根据核心需求，我们将使用本地 SQLite 数据库。这是实现一个无需独立数据库服务器、数据可移植的独立应用的关键。在配置 AdminSite 时，必须使用正确的异步数据库连接字符串 sqlite+aiosqlite:///amisadmin.db 2。这一选择并非随意的技术细节，而是确保后端在处理数据库操作时不会阻塞 GUI 线程的重要架构决策。由于 FastAPI 是一个异步框架，使用同步数据库驱动会在 I/O 操作期间阻塞整个事件循环，这在最终的混合应用中可能导致界面冻结，严重影响用户体验。因此，从项目伊始就坚持异步优先的原则，对保证最终桌面应用的响应性和稳定性至关重要。

### **1.2 实现完全的离线自主运行**

**问题分析**：默认情况下，fastapi-amis-admin 及其依赖的前端框架 Amis，以及 FastAPI 自带的交互式 API 文档（Swagger UI 和 ReDoc），都会从公共内容分发网络（CDN）加载其所需的 JavaScript 和 CSS 资源 3。这直接违反了应用必须在无网络环境下运行的核心要求。

**解决方案**：为了解决这个问题，我们将利用 fastapi-amis-admin-offline 这个专门为此场景开发的 Python 包。该包的存在本身就揭示了一个普遍的开发挑战：许多现代Web框架为了简化开发流程而采用“在线优先”的设计，默认依赖CDN。这为那些需要在企业内网、隔离环境或独立桌面应用中部署的场景带来了障碍 6。

fastapi-amis-admin-offline 正是填补这一鸿沟的工具。

**代码实现**：实现过程非常直接。首先，安装该依赖包：

Bash

pip install fastapi-amis-admin-offline

然后，在 FastAPI 应用实例化之后，应用一个补丁函数。该函数会智能地重写 fastapi-amis-admin 和 FastAPI 内部指向 CDN 的 URL，使其转而从 fastapi-amis-admin-offline 包内自带的本地化静态文件中提供服务 8。

以下是关键的代码实现：

Python

\# backend/main.py

from fastapi import FastAPI  
from fastapi\_amis\_admin.admin.site import AdminSite  
from fastapi\_amis\_admin.admin.settings import Settings  
from fastapi\_amis\_admin\_offline import patch\_offline  \# 关键导入

\# 1\. 标准的应用和管理站点设置  
app \= FastAPI()  
site \= AdminSite(settings=Settings(database\_url\_async='sqlite+aiosqlite:///amisadmin.db'))

\# 2\. 应用离线资源补丁  
\# 这一步是实现完全离线的核心  
patch\_offline(app)

\#... 在这里注册你的管理模型...

\# 3\. 挂载管理站点  
site.mount\_app(app)

通过调用 patch\_offline(app)，我们确保了应用的所有前端资源都已本地化，为后续打包成独立桌面应用奠定了坚实的基础。

### **1.3 定义并注册管理模型**

为了构建一个功能完整且可供测试的界面，我们需要定义数据模型并将其注册到管理后台。

首先，在 backend/models.py 文件中，我们使用 SQLModel 定义一个简单的 Task 模型：

Python

\# backend/models.py

from typing import Optional  
from sqlmodel import Field, SQLModel

class Task(SQLModel, table=True):  
    id: Optional\[int\] \= Field(default=None, primary\_key=True, nullable=False)  
    name: str \= Field(title="任务名称", max\_length=100)  
    description: Optional\[str\] \= Field(default=None, title="任务描述", max\_length=255)  
    is\_completed: bool \= Field(default=False, title="是否完成")

接着，在 backend/main.py 中，我们为这个模型创建一个 ModelAdmin 类，并通过 @site.register\_admin 装饰器将其注册到 AdminSite 实例中 1。

Python

\# backend/main.py (续)

from.models import Task  
from fastapi\_amis\_admin.admin import admin

\#... app, site, patch\_offline 的代码...

@site.register\_admin  
class TaskAdmin(admin.ModelAdmin):  
    page\_schema \= '任务管理'  
    model \= Task  
    \# 定义在列表中显示的字段  
    list\_display \=

\#... site.mount\_app(app)...

完成这些步骤后，运行后端应用（例如，使用 uvicorn backend.main:app），访问 http://127.0.0.1:8000/admin，你将看到一个功能齐全的任务管理界面。这个界面就是我们最终将嵌入桌面应用窗口的视图。

---

## **第二部分：混合架构：集成 pywebview 原生 GUI**

本章将详细介绍混合应用的核心技术：在后台线程中启动 FastAPI 服务器，并将其用户界面呈现在由 pywebview 管理的原生桌面窗口中。

### **2.1 多线程应用核心**

**架构的必然性**：Web 服务器（如 Uvicorn）和 GUI 事件循环（如 pywebview）本质上都是阻塞式进程。它们无法在同一个线程中顺序执行，否则一个会阻止另一个的运行。因此，采用多线程架构是实现此方案的唯一途径 9。

**实现方案**：我们将创建一个主运行脚本（例如 main\_desktop.py），它将作为整个桌面应用的入口点。该脚本的职责是：

1. 从后端模块导入 FastAPI 的 app 对象。  
2. 定义一个 run\_server() 函数，该函数负责以编程方式配置并启动 Uvicorn 服务器。一个至关重要的细节是，必须将 reload 参数设置为 False。因为 Uvicorn 的热重载机制在打包后会引发问题，它依赖于监控文件系统变化并重新启动子进程，这在单一可执行文件环境中会表现异常，甚至导致无限的进程创建循环 12。  
3. 实例化一个 threading.Thread，将其目标设置为 run\_server() 函数。此线程必须被配置为守护线程（daemon=True），这样当主 GUI 线程（即用户关闭窗口时）退出时，该后台服务器线程能够被自动终止，防止应用关闭后仍有僵尸进程残留 13。

### **2.2 健壮的进程生命周期管理**

**问题**：仅仅将服务器线程设置为守护线程是一种简单但不够健壮的方案。它无法保证 Uvicorn 服务器被优雅地关闭。在主线程突然退出的情况下，服务器可能没有机会释放网络端口、关闭数据库连接或完成正在进行的写操作。这可能导致下次启动时端口被占用，或者更严重地，导致 SQLite 数据库文件损坏。

**解决方案**：为了实现优雅停机（Graceful Shutdown），我们需要一种更明确的跨线程通信机制。我们将采用一种更直接的服务器控制方法，而不是依赖 threading.Event。具体步骤如下：

1. 在主线程中定义一个全局变量来持有 uvicorn.Server 的实例。  
2. 在 run\_server 线程函数中，我们不直接调用 uvicorn.run()，而是先创建一个 uvicorn.Config 对象，然后用它来实例化 uvicorn.Server。最后调用 server.run() 来启动服务。  
3. pywebview 提供了丰富的窗口事件钩子。我们将利用 on\_closing 事件 11。当用户点击窗口的关闭按钮时，这个事件会被触发。  
4. 在 on\_closing 事件处理器中，我们访问全局的 server 实例，并将其 should\_exit 属性设置为 True。这个属性是 Uvicorn 内部用来控制其主循环的标志。设置后，Uvicorn 会完成当前请求的处理，然后干净地退出循环，释放所有资源。

### **2.3 窗口创建与服务器通信**

在启动后台服务器线程后，主线程将继续执行，创建 pywebview 窗口。

1. 调用 webview.create\_window() 来创建原生窗口 17。  
2. url 参数将被设置为本地 FastAPI 服务器的管理后台地址，例如 http://127.0.0.1:8000/admin。  
3. 将我们定义的 on\_closing 处理器绑定到窗口的 closing 事件上。  
4. 最后，调用阻塞函数 webview.start()。这将启动 GUI 事件循环，显示窗口，并使主线程在此处等待，直到所有 pywebview 窗口被关闭。

这种架构选择，即使用 pywebview 作为 GUI 包装器，实际上是强制整个应用程序遵循一个严格的客户端-服务器模型，尽管它完全运行在单一的本地机器上。这与传统的单体桌面应用（如使用 Tkinter 或 PyQt）有着根本性的区别。在后者的模型中，UI 元素（如按钮）可以直接调用后端的 Python 函数。而在我们的架构中，所有前端（amis-admin 界面）与后端（FastAPI 应用）的交互都必须通过本地 HTTP 请求进行。这意味着开发者即使在构建一个“桌面应用”，也必须始终以 API 端点、HTTP 状态管理和异步通信的思维模式进行设计。这本质上是在一台机器上构建和运行一个微型的分布式系统。

以下是集成了上述逻辑的 main\_desktop.py 完整代码结构：

Python

\# main\_desktop.py

import webview  
import uvicorn  
import threading  
import time  
from backend.main import app  \# 从后端模块导入 FastAPI app

\# 全局变量，用于在不同线程间共享 uvicorn.Server 实例  
server\_instance \= None  
server\_thread \= None

def run\_server():  
    """在独立线程中运行 Uvicorn 服务器"""  
    global server\_instance  
    config \= uvicorn.Config(  
        app,  
        host="127.0.0.1",  
        port=8000,  
        log\_level="info",  
        \# 必须禁用热重载  
        reload=False  
    )  
    server\_instance \= uvicorn.Server(config)  
    server\_instance.run()

def on\_closing():  
    """当 webview 窗口关闭时触发"""  
    print("窗口正在关闭，准备停止后台服务器...")  
    if server\_instance:  
        \# 这是优雅关闭 Uvicorn 的关键  
        server\_instance.should\_exit \= True

def start\_app():  
    """启动整个应用程序"""  
    global server\_thread  
    \# 启动服务器线程  
    server\_thread \= threading.Thread(target=run\_server)  
    \# 设置为守护线程，以防万一主线程崩溃  
    server\_thread.daemon \= True  
    server\_thread.start()

    \# 等待一小段时间，确保服务器已启动并监听端口  
    time.sleep(2)

    \# 创建 pywebview 窗口  
    window \= webview.create\_window(  
        'FastAPI 管理后台',  
        'http://127.0.0.1:8000/admin',  
        width=1280,  
        height=800,  
        resizable=True  
    )  
    \# 绑定关闭事件  
    window.events.closing \+= on\_closing

    \# 启动 GUI 事件循环 (此调用是阻塞的)  
    webview.start(debug=True) \# 在开发时启用 debug=True

    \# 当 webview.start() 返回后 (所有窗口已关闭), 等待服务器线程完全退出  
    print("GUI 已关闭，等待服务器线程结束...")  
    if server\_thread:  
        server\_thread.join()  
    print("应用程序已完全关闭。")

if \_\_name\_\_ \== '\_\_main\_\_':  
    start\_app()

这种优雅停机机制不仅仅是为了避免程序错误或资源泄露。在一个依赖本地文件数据库的应用中，它直接关系到数据的完整性。如果用户在界面上提交了一个表单，该操作会触发一个对后端的 API 调用，进而对 SQLite 数据库进行写操作。若此时用户立即关闭窗口，一个不健壮的系统会瞬间杀死服务器进程，导致写操作被中断。这极有可能使数据库文件处于一个不一致甚至损坏的状态。因此，我们实现的这个干净的关闭序列，是保障应用持久化状态可靠性的核心功能，而非可有可无的优化。

---

## **第三部分：实现并发后台处理**

本节将解决应用需在后台执行独立于用户界面交互的长时间运行任务的需求，例如定时数据采集或与外部接口交互。

### **3.1 设计后台工作线程**

与 Uvicorn 服务器类似，任何长时间运行的任务都必须在自己的线程中执行，以避免阻塞 GUI 和 Web 服务器。我们将设计一个简单的数据采集工作线程。

1. **独立的关闭信号**：为了能够独立控制后台任务，同时响应主应用的关闭事件，我们将使用 threading.Event。这个事件对象将作为所有后台线程的“全局停机信号”。  
2. **任务循环**：工作线程的主体是一个循环，它会持续运行，直到接收到停机信号。在循环的每次迭代中，它会执行具体的任务逻辑（例如，API 请求、数据处理），然后休眠一段预设的时间。检查 shutdown\_event.is\_set() 是循环的退出条件 18。

Python

\# background/worker.py

import time  
import sqlite3  
from pathlib import Path

\# 假设数据库文件与 main\_desktop.py 在同一级别  
DB\_PATH \= Path(\_\_file\_\_).parent.parent / "amisadmin.db"

def background\_task(shutdown\_event):  
    """一个模拟后台数据采集任务的函数"""  
    print("后台工作线程已启动。")  
    counter \= 0  
    while not shutdown\_event.is\_set():  
        try:  
            \# 1\. 执行任务  
            print(f"后台任务：正在执行第 {counter \+ 1} 次数据采集...")  
            \# 在这里执行实际的数据采集或 API 调用  
            new\_data\_name \= f"后台任务创建于 {time.strftime('%Y-%m-%d %H:%M:%S')}"

            \# 2\. 与数据库交互  
            conn \= sqlite3.connect(DB\_PATH)  
            cursor \= conn.cursor()  
            \# 注意：这里的表名 'task' 必须与 SQLModel 定义的表名一致  
            cursor.execute("INSERT INTO task (name, is\_completed) VALUES (?,?)", (new\_data\_name, False))  
            conn.commit()  
            conn.close()  
            print(f"后台任务：已将新数据 '{new\_data\_name}' 存入数据库。")

            counter \+= 1

            \# 3\. 等待下一次执行 (同时允许快速响应关闭信号)  
            \# 使用 wait() 代替 time.sleep()  
            shutdown\_event.wait(timeout=15) \# 等待15秒

        except sqlite3.OperationalError as e:  
            if "database is locked" in str(e):  
                print("后台任务：数据库被锁定，将在下次循环重试。")  
                shutdown\_event.wait(timeout=5)  
            else:  
                print(f"后台任务：发生数据库错误: {e}")  
                break  
        except Exception as e:  
            print(f"后台任务：发生未知错误: {e}")  
            break

    print("后台工作线程已接收到关闭信号，正在退出。")

### **3.2 状态管理与数据库交互**

在我们的架构中，后台工作线程需要一种方式来将其处理结果传递给用户界面。最直接、最解耦的方法是使用共享的 SQLite 数据库作为通信媒介。

* **数据流**：后台工作线程将其采集或处理的数据直接写入数据库中的特定表。当用户在 fastapi-amis-admin 界面上进行刷新或查看列表操作时，FastAPI 后端会从同一张表中读取数据并将其展示出来。  
* **架构优势**：这种模式将数据库从一个单纯的数据存储提升为应用的核心状态管理器和事实上的异步消息队列。它极大地简化了线程间的通信逻辑。工作线程和 Web 服务器线程无需直接感知对方的存在，它们只需要共同遵守数据库的表结构约定即可。这种松耦合的设计使得系统更加模块化，易于维护和调试。  
* **线程安全考量**：多个线程（Web 服务器线程和后台工作线程）同时访问同一个 SQLite 文件，必须谨慎处理并发问题。虽然现代 SQLite 和 aiosqlite 在并发性上有所改进（特别是通过 WAL 模式），但写操作本质上仍然是串行的。当一个线程正在执行写事务时，数据库文件会被锁定。如果此时另一个线程也尝试写入，就会收到 OperationalError: database is locked 的错误。我们的后台任务代码中已经通过 try...except 块捕获了此异常，并在发生锁定时进行短暂等待和重试。这是处理 SQLite 并发写入的必要实践。

在 main\_desktop.py 中，我们需要集成这个工作线程的启动和关闭逻辑：

Python

\# main\_desktop.py (修改版)

\#... 其他导入...  
from background.worker import background\_task

\# 全局停机信号  
shutdown\_event \= threading.Event()

\#... run\_server 函数不变...

def on\_closing():  
    """当 webview 窗口关闭时触发"""  
    print("窗口正在关闭，发送停机信号...")  
    shutdown\_event.set() \# 设置事件，通知所有后台线程  
    if server\_instance:  
        server\_instance.should\_exit \= True

def start\_app():  
    """启动整个应用程序"""  
    global server\_thread  
      
    \# 启动服务器线程  
    server\_thread \= threading.Thread(target=run\_server)  
    server\_thread.daemon \= True  
    server\_thread.start()

    \# 启动后台工作线程  
    worker\_thread \= threading.Thread(target=background\_task, args=(shutdown\_event,))  
    worker\_thread.daemon \= True  
    worker\_thread.start()

    \#... 创建和启动 webview 的代码...

    \# 等待线程结束  
    print("GUI 已关闭，等待所有后台线程结束...")  
    if server\_thread:  
        server\_thread.join()  
    worker\_thread.join() \# 确保工作线程也已干净地退出  
    print("应用程序已完全关闭。")

if \_\_name\_\_ \== '\_\_main\_\_':  
    start\_app()

值得注意的是，后台任务的性能特征会直接影响用户体验，尽管它运行在独立的线程中。一个过于激进、频繁进行大量数据库写操作的后台任务，可能会长时间地持有数据库写锁。这会导致当用户在界面上执行需要读写数据库的操作时，Web 服务器线程因无法获得数据库访问权而被阻塞。最终，用户会感觉到界面卡顿或无响应。因此，后台任务的设计（例如，采用批量写入、合理的休眠间隔、优化事务范围）不仅仅是后端的技术问题，它也是保证前端用户体验流畅性的关键一环。

---

## **第四部分：使用 PyInstaller 进行打包与分发**

这是将我们的 Python 项目转变为可在 Windows 和 macOS 上独立运行的可执行文件的最后也是最关键的一步。

### **4.1 策略性工具选择：PyInstaller vs. Nuitka**

在选择打包工具时，PyInstaller 和 Nuitka 是两个主要选项 19。

* **PyInstaller**：它是一个“打包器”或“捆绑器”。它将 Python 脚本编译后的字节码（.pyc 文件）、所有依赖项以及一个 Python 解释器捆绑在一起，形成一个可执行文件或文件夹。它的构建速度相对较快，配置也更为直接 21。  
* **Nuitka**：它是一个真正的 Python “编译器”。它将 Python 代码转换成 C 语言代码，然后调用本地的 C 编译器（如 GCC 或 MSVC）将其编译成原生机器码。这通常能带来一定的性能提升和更好的代码混淆效果，但代价是编译时间显著增长，且配置过程可能更复杂 19。

**决策依据**：对于我们当前的应用场景——一个主要由本地 HTTP 请求和数据库 I/O 构成的 I/O 密集型应用——性能瓶颈在于等待数据读写，而非 CPU 密集型计算。因此，Nuitka 编译带来的性能增益微乎其微。相比之下，PyInstaller 的快速构建能力、成熟的社区支持以及针对数据文件和“隐藏导入”的强大处理机制，使其成为更实用、更高效的选择。

**表 1: 打包工具对比 (PyInstaller vs. Nuitka)**

| 特性 | PyInstaller | Nuitka | 选择依据 |
| :---- | :---- | :---- | :---- |
| **构建过程** | 捆绑 .pyc 文件和解释器。 | 将 Python 编译为 C，再编译为原生二进制文件。 | PyInstaller 的过程明显更快，便于在开发和调试打包问题时快速迭代 21。 |
| **运行性能** | 原生 Python 性能。 | 中等到显著的性能提升（可达 4 倍）19。 | 对于 I/O 密集型应用，Nuitka 的 CPU 优化带来的实际效益有限。 |
| **逆向工程难度** | 相对容易反编译 .pyc 文件 22。 | 逆向原生机器码难度更高 19。 | 对于内部工具或非商业敏感应用，此项不是主要考量。 |
| **配置复杂度** | 相对简单，对许多库有成熟的钩子（hooks）。 | 更复杂，需要 C 编译器环境，构建失败的可能性更高 20。 | PyInstaller 的生态系统对于处理像 FastAPI 这样依赖复杂的应用更为稳健。 |
| **交叉编译** | 不支持 22。 | 不支持 23。 | 两者都要求在目标操作系统上进行构建，此项无差异。 |

### **4.2 精心制作 PyInstaller 构建配置 (.spec 文件)**

直接使用命令行进行复杂的打包通常是不可靠且难以维护的。最佳实践是先通过命令行生成一个 .spec 文件，然后对其进行精细化修改，以实现最大程度的控制和可复现性。

Bash

\# 生成初始 spec 文件  
pyi-makespec \--noconfirm \--windowed \--name MyDesktopApp main\_desktop.py

这将创建一个 MyDesktopApp.spec 文件。我们需要对它进行如下修改：

* **处理隐藏导入 (Hidden Imports)**：FastAPI、Pydantic 和 Uvicorn 等现代库广泛使用动态导入（例如 importlib.import\_module()），PyInstaller 的静态分析器往往无法检测到这些导入，导致打包后的应用在运行时因 ModuleNotFoundError 而崩溃 24。我们必须在  
  .spec 文件的 hiddenimports 列表中手动添加这些模块。根据社区经验，对于 FastAPI/Uvicorn 应用，常见的隐藏导入包括 uvicorn.lifespan、uvicorn.loops、uvicorn.protocols 及其子模块，以及当使用字符串形式（如 "app:app"）启动时的主应用模块本身 25。  
* **捆绑数据文件 (Data Files)**：我们的应用依赖非代码文件，如 SQLite 数据库 (amisadmin.db) 和应用程序图标。必须使用 .spec 文件中的 datas 参数来告知 PyInstaller 将这些文件包含在最终的包中 28。  
  datas 是一个元组列表，每个元组包含源文件路径和在包内的目标路径。路径分隔符在不同平台是不同的，Windows 上是分号 ;，macOS 和 Linux 上是冒号 : 29。  
* **解决多进程问题**：在打包的应用中，使用 multiprocessing 模块（Uvicorn 的多工作进程模式内部就使用了它）可能会导致一个“启动炸弹”——子进程会再次执行主程序，无限地创建新的子进程。为避免此问题，必须在程序入口点（if \_\_name\_\_ \== '\_\_main\_\_': 块的顶部）调用 multiprocessing.freeze\_support() 26。同时，我们已在服务器配置中禁用了多工作进程模式，这对于桌面应用是正确的选择。

以下是一个经过修改的、适用于我们项目的 .spec 文件示例：

Python

\# MyDesktopApp.spec

import multiprocessing  
multiprocessing.freeze\_support() \# 必须在顶部调用

block\_cipher \= None

a \= Analysis(\['main\_desktop.py'\],  
             pathex=,  
             binaries=,  
             datas=,  
             hiddenimports=\[  
                 'uvicorn.logging',  
                 'uvicorn.loops',  
                 'uvicorn.loops.auto',  
                 'uvicorn.protocols',  
                 'uvicorn.protocols.http',  
                 'uvicorn.protocols.http.auto',  
                 'uvicorn.protocols.websockets',  
                 'uvicorn.protocols.websockets.auto',  
                 'uvicorn.lifespan',  
                 'uvicorn.lifespan.on',  
                 'fastapi\_amis\_admin\_offline' \# 确保离线包也被包含  
             \],  
             hookspath=,  
             hooksconfig={},  
             runtime\_hooks=,  
             excludes=,  
             win\_no\_prefer\_redirects=False,  
             win\_private\_assemblies=False,  
             cipher=block\_cipher,  
             noarchive=False)  
pyz \= PYZ(a.pure, a.zipped\_data,  
             cipher=block\_cipher)

exe \= EXE(pyz,  
          a.scripts,  
          a.binaries,  
          a.zipfiles,  
          a.datas,  
         ,  
          name='MyDesktopApp',  
          debug=False,  
          bootloader\_ignore\_signals=False,  
          strip=False,  
          upx=True,  
          upx\_exclude=,  
          runtime\_tmpdir=None,  
          console=False, \# 关键：对于 GUI 应用，此项必须为 False，等同于 \--windowed  
          disable\_windowed\_traceback=False,  
          target\_arch=None,  
          codesign\_identity=None,  
          entitlements\_file=None,  
          icon='assets/icon.ico') \# 为 Windows EXE 设置图标

app \= BUNDLE(exe,  
             name='MyDesktopApp.app',  
             icon='assets/icon.icns', \# 为 macOS.app 包设置图标  
             bundle\_identifier='com.mycompany.mydesktopapp') \# macOS 包标识符

**表 2: 桌面应用打包的关键 PyInstaller 选项**

| 选项/Spec 参数 | 描述 | 平台特定说明 |
| :---- | :---- | :---- |
| \-F, \--onefile | 创建一个单文件可执行程序。运行时解压到临时目录。 | 启动速度比 \--onedir 慢 21。便于分发。 |
| \-D, \--onedir | 创建一个包含可执行文件和所有依赖项的文件夹（默认）。 | 启动速度快。便于调试，因为可以检查捆绑的文件。 |
| \-w, \--windowed, console=False | 启动时不显示黑色控制台窗口。 | **GUI 应用的必备选项**。在 macOS 上，此选项是构建 .app 包的必要条件 32。 |
| \--add-data \<源:目标\> | 捆绑非代码文件（如数据库、图标、配置文件）。 | 路径分隔符：Windows 用 ;，macOS/Linux 用 : 29。 |
| \--hidden-import \<模块\> | 显式包含 PyInstaller 静态分析遗漏的模块。 | 对于使用动态导入的库（如 FastAPI, Uvicorn）至关重要 25。 |
| \-i \<文件\>, icon=\<文件\> | 设置应用程序图标。 | Windows 需要 .ico 文件，macOS 需要 .icns 文件 32。 |
| \--osx-bundle-identifier \<ID\> | 设置 macOS .app 包的 CFBundleIdentifier。 | 在 macOS 上进行代码签名和公证的必要条件 32。 |

### **4.3 构建 Windows 可执行文件**

有了配置好的 .spec 文件后，在 Windows 系统上执行以下命令：

Bash

pyinstaller MyDesktopApp.spec

这将在 dist 目录下生成一个 MyDesktopApp 文件夹，其中包含了 .exe 文件以及所有必要的依赖项。console=False 的设置确保了双击运行时不会出现一个多余的命令提示符窗口 34。

### **4.4 构建 macOS 应用程序包**

同样地，在 macOS 系统上执行相同的命令：

Bash

pyinstaller MyDesktopApp.spec

在 macOS 上，由于 .spec 文件中配置了 BUNDLE 对象，PyInstaller 会在 dist 目录下生成一个标准的 MyDesktopApp.app 应用程序包 32。这是一个特殊的文件夹，其内部结构（如

Contents/MacOS/ 和 Contents/Resources/）符合苹果的规范，用户可以直接双击运行。

一个值得强调的工作流程是：在开发和调试阶段，应始终使用 \--onedir（或 onedir=True）模式。这种模式创建的输出是一个透明的文件夹结构，当应用启动失败时，开发者可以直接检查文件夹内容，确认所需的库、数据文件是否被正确打包。而 \--onefile 模式将所有内容压缩成一个不透明的二进制文件，这使得调试缺失文件的问题变得异常困难。只有在 onedir 模式下应用运行完全正常后，才应切换到 onefile 模式以生成最终的、便于分发的单个可执行文件。

### **4.5 构建后考量：代码签名的必要性**

在现代操作系统中，分发未签名的应用程序几乎是不可行的。Windows 的 SmartScreen 和 macOS 的 Gatekeeper 都会默认阻止或强烈警告用户不要运行来源不明的未签名代码。

* **Windows**: 需要购买一个 Authenticode 代码签名证书，并使用 Windows SDK 中的 signtool.exe 工具对生成的 .exe 文件进行签名 38。  
* **macOS**: 过程更为复杂。开发者需要注册苹果开发者计划（年费），获取一个开发者 ID 证书。然后，使用 codesign 命令行工具对 .app 包进行签名，并且必须启用“强化运行时”（Hardened Runtime）。最后，为了让应用能在其他 Mac 电脑上顺利运行，还必须将签名后的应用上传到苹果的公证服务（Notarization Service）进行自动化安全扫描。这是一个强制性的步骤 39。

此外，PyInstaller 和 Nuitka 均不支持交叉编译 22，这一技术限制带来了重要的操作性要求。它意味着必须在目标操作系统上进行构建——在 Windows 机器上构建

.exe，在 macOS 机器上构建 .app。这直接影响了项目的持续集成/持续部署（CI/CD）流程。一个只包含单一操作系统的构建流水线是无法完成任务的；它必须包含 Windows 和 macOS 两种环境的构建节点（runner）。因此，在项目规划初期就必须考虑到这种多操作系统构建环境的搭建和维护成本。

---

## **结论：架构合成与最终项目结构**

本报告详细阐述了如何将一个基于 fastapi-amis-admin 的 Web 应用，通过 pywebview 和 PyInstaller 成功转型为一个功能齐全、支持离线运行、跨平台的独立桌面应用程序。

我们采用的“盒中客户端-服务器”（client-server-in-a-box）多线程架构，成功地满足了所有用户需求：

1. **框架集成**：fastapi-amis-admin 作为核心 UI 和后端逻辑，功能完整。  
2. **离线运行**：通过 fastapi-amis-admin-offline 补丁，所有资源完全本地化。  
3. **后台任务**：通过独立的、可控的后台线程实现，使用数据库进行解耦通信。  
4. **交互界面**：pywebview 将强大的 Web UI 无缝呈现在原生窗口中。  
5. **本地数据**：使用可移植的 SQLite 数据库，无需外部依赖。

通过对进程生命周期的精心管理，我们确保了应用的稳定性和数据完整性。通过对打包过程的深入剖析，我们提供了一条从开发到分发的可行路径。

最终，一个组织良好、可作为模板的项目结构如下所示，它凝聚了本报告中讨论的所有最佳实践：

/my-desktop-app/  
├── backend/  
│   ├── \_\_init\_\_.py  
│   ├── main.py         \# FastAPI 应用, AdminSite, 离线补丁  
│   └── models.py       \# SQLModel 定义  
├── background/  
│   └── worker.py       \# 后台任务逻辑  
├── assets/  
│   ├── icon.ico        \# Windows 图标  
│   └── icon.icns       \# macOS 图标  
├── main\_desktop.py     \# 应用主入口: 线程管理, pywebview, 优雅停机  
├── MyDesktopApp.spec   \# PyInstaller 配置文件  
├── requirements.txt    \# Python 依赖  
└── amisadmin.db        \# 本地 SQLite 数据库文件

遵循此指南中概述的架构原则和具体实现步骤，开发者能够充满信心地构建和部署复杂的、基于 Web 技术的现代桌面应用程序。

#### **引用的著作**

1. amisadmin/fastapi-amis-admin \- GitHub, 访问时间为 八月 22, 2025， [https://github.com/amisadmin/fastapi-amis-admin](https://github.com/amisadmin/fastapi-amis-admin)  
2. FastAPI-Amis-Admin: Index, 访问时间为 八月 22, 2025， [https://docs.amis.work/](https://docs.amis.work/)  
3. Site configuration \- FastAPI-Amis-Admin, 访问时间为 八月 22, 2025， [https://docs.amis.work/tutorials/basic/Settings/](https://docs.amis.work/tutorials/basic/Settings/)  
4. Quick start \- FastAPI-Amis-Admin, 访问时间为 八月 22, 2025， [https://docs.amis.work/tutorials/quickstart/](https://docs.amis.work/tutorials/quickstart/)  
5. Custom Docs UI Static Assets (Self-Hosting) \- FastAPI, 访问时间为 八月 22, 2025， [https://fastapi.tiangolo.com/how-to/custom-docs-ui-assets/](https://fastapi.tiangolo.com/how-to/custom-docs-ui-assets/)  
6. fastapi-amis-admin-offline-0.1.0 \- مخزن ملی منابع متن باز, 访问时间为 八月 22, 2025， [https://www.iranrepo.ir/repo/library/Python/Others/fastapi-amis-admin-offline-0.1.0.html](https://www.iranrepo.ir/repo/library/Python/Others/fastapi-amis-admin-offline-0.1.0.html)  
7. fastapi-amis-admin-offline/MANIFEST.in at main \- GitHub, 访问时间为 八月 22, 2025， [https://github.com/liunux4odoo/fastapi-amis-admin-offline/blob/main/MANIFEST.in](https://github.com/liunux4odoo/fastapi-amis-admin-offline/blob/main/MANIFEST.in)  
8. liunux4odoo/fastapi-amis-admin-offline: make fastapi ... \- GitHub, 访问时间为 八月 22, 2025， [https://github.com/liunux4odoo/fastapi-amis-admin-offline](https://github.com/liunux4odoo/fastapi-amis-admin-offline)  
9. API | pywebview (v2.4), 访问时间为 八月 22, 2025， [https://pywebview.flowrl.com/2.4/guide/api.html](https://pywebview.flowrl.com/2.4/guide/api.html)  
10. How to build a Python desktop app with pywebview and Flask \- Medium, 访问时间为 八月 22, 2025， [https://medium.com/@nohkachi/how-to-build-a-python-desktop-app-with-pywebview-and-flask-73025115e061](https://medium.com/@nohkachi/how-to-build-a-python-desktop-app-with-pywebview-and-flask-73025115e061)  
11. Usage | pywebview \- Example, 访问时间为 八月 22, 2025， [https://pywebview.flowrl.com/guide/usage](https://pywebview.flowrl.com/guide/usage)  
12. python 3.x \- BottlePy and PyWebView \- Stack Overflow, 访问时间为 八月 22, 2025， [https://stackoverflow.com/questions/41948437/bottlepy-and-pywebview](https://stackoverflow.com/questions/41948437/bottlepy-and-pywebview)  
13. threading — Thread-based parallelism — Python 3.13.7 documentation, 访问时间为 八月 22, 2025， [https://docs.python.org/3/library/threading.html](https://docs.python.org/3/library/threading.html)  
14. Pywebview blocks flask app unless I open two webviews \- Stack Overflow, 访问时间为 八月 22, 2025， [https://stackoverflow.com/questions/43368875/pywebview-blocks-flask-app-unless-i-open-two-webviews](https://stackoverflow.com/questions/43368875/pywebview-blocks-flask-app-unless-i-open-two-webviews)  
15. Events | pywebview \- Example, 访问时间为 八月 22, 2025， [https://pywebview.flowrl.com/3.7/examples/events.html](https://pywebview.flowrl.com/3.7/examples/events.html)  
16. Events | pywebview, 访问时间为 八月 22, 2025， [https://pywebview.flowrl.com/examples/events.html](https://pywebview.flowrl.com/examples/events.html)  
17. API | pywebview \- Example, 访问时间为 八月 22, 2025， [https://pywebview.flowrl.com/api/](https://pywebview.flowrl.com/api/)  
18. Starting and Stopping Python Threads With Events in Python Threading Module. : 4 Steps, 访问时间为 八月 22, 2025， [https://www.instructables.com/Starting-and-Stopping-Python-Threads-With-Events-i/](https://www.instructables.com/Starting-and-Stopping-Python-Threads-With-Events-i/)  
19. What is differences of Nuitka vs PyInstaller? : r/learnpython \- Reddit, 访问时间为 八月 22, 2025， [https://www.reddit.com/r/learnpython/comments/1g2wd3j/what\_is\_differences\_of\_nuitka\_vs\_pyinstaller/](https://www.reddit.com/r/learnpython/comments/1g2wd3j/what_is_differences_of_nuitka_vs_pyinstaller/)  
20. Compilation vs Bundling: The Real Differences Between Nuitka and PyInstaller : r/Python, 访问时间为 八月 22, 2025， [https://www.reddit.com/r/Python/comments/1meeftd/compilation\_vs\_bundling\_the\_real\_differences/](https://www.reddit.com/r/Python/comments/1meeftd/compilation_vs_bundling_the_real_differences/)  
21. Python on the Go: PyInstaller and Nuitka | by Max Pyatishev \- Medium, 访问时间为 八月 22, 2025， [https://medium.com/@mpyatishev/python-on-the-go-pyinstaller-and-nuitka-d76e18650763](https://medium.com/@mpyatishev/python-on-the-go-pyinstaller-and-nuitka-d76e18650763)  
22. Python Executable Generators \- PyInstaller vs. Nuitka vs. CX Freeze \- Sparx Engineering, 访问时间为 八月 22, 2025， [https://sparxeng.com/blog/software/python-standalone-executable-generators-pyinstaller-nuitka-cx-freeze](https://sparxeng.com/blog/software/python-standalone-executable-generators-pyinstaller-nuitka-cx-freeze)  
23. I don't normally use Python. When I see something that I'd like to install, and \- Hacker News, 访问时间为 八月 22, 2025， [https://news.ycombinator.com/item?id=36308487](https://news.ycombinator.com/item?id=36308487)  
24. When Things Go Wrong — PyInstaller 6.15.0 documentation, 访问时间为 八月 22, 2025， [https://pyinstaller.org/en/stable/when-things-go-wrong.html](https://pyinstaller.org/en/stable/when-things-go-wrong.html)  
25. Building the FastAPI example using Pyinstaller · Issue \#691 · zauberzeug/nicegui \- GitHub, 访问时间为 八月 22, 2025， [https://github.com/zauberzeug/nicegui/issues/691](https://github.com/zauberzeug/nicegui/issues/691)  
26. uvicorn and fastAPI with pyinstaller problem when uvicorn workers\>1 \- Stack Overflow, 访问时间为 八月 22, 2025， [https://stackoverflow.com/questions/65438069/uvicorn-and-fastapi-with-pyinstaller-problem-when-uvicorn-workers1](https://stackoverflow.com/questions/65438069/uvicorn-and-fastapi-with-pyinstaller-problem-when-uvicorn-workers1)  
27. PyInstaller and FastAPI (maximum recursion depth exceeded) \- Stack Overflow, 访问时间为 八月 22, 2025， [https://stackoverflow.com/questions/61491358/pyinstaller-and-fastapi-maximum-recursion-depth-exceeded](https://stackoverflow.com/questions/61491358/pyinstaller-and-fastapi-maximum-recursion-depth-exceeded)  
28. After pakage a python to a exe with pyinstaller, why it can not run on a new computer?, 访问时间为 八月 22, 2025， [https://stackoverflow.com/questions/78045053/after-pakage-a-python-to-a-exe-with-pyinstaller-why-it-can-not-run-on-a-new-com](https://stackoverflow.com/questions/78045053/after-pakage-a-python-to-a-exe-with-pyinstaller-why-it-can-not-run-on-a-new-com)  
29. Packaging PyQt5 applications into a macOS app with PyInstaller \- Python GUIs, 访问时间为 八月 22, 2025， [https://www.pythonguis.com/tutorials/packaging-pyqt5-applications-pyinstaller-macos-dmg/](https://www.pythonguis.com/tutorials/packaging-pyqt5-applications-pyinstaller-macos-dmg/)  
30. mohammadhasananisi/compile\_fastapi: compile fastapi ... \- GitHub, 访问时间为 八月 22, 2025， [https://github.com/mohammadhasananisi/compile\_fastapi](https://github.com/mohammadhasananisi/compile_fastapi)  
31. Common Issues and Pitfalls — PyInstaller 6.15.0 documentation, 访问时间为 八月 22, 2025， [https://pyinstaller.org/en/stable/common-issues-and-pitfalls.html](https://pyinstaller.org/en/stable/common-issues-and-pitfalls.html)  
32. Using PyInstaller, 访问时间为 八月 22, 2025， [https://pyinstaller.org/en/v5.13.1/usage.html](https://pyinstaller.org/en/v5.13.1/usage.html)  
33. mac os x app bundle built from pyinstaller doesn't work correctly \- Stack Overflow, 访问时间为 八月 22, 2025， [https://stackoverflow.com/questions/18328703/mac-os-x-app-bundle-built-from-pyinstaller-doesnt-work-correctly](https://stackoverflow.com/questions/18328703/mac-os-x-app-bundle-built-from-pyinstaller-doesnt-work-correctly)  
34. Hide the console of an .exe file created with PyInstaller in Tkinter \- GeeksforGeeks, 访问时间为 八月 22, 2025， [https://www.geeksforgeeks.org/python/hide-the-console-of-an-exe-file-created-with-pyinstaller-in-tkinter/](https://www.geeksforgeeks.org/python/hide-the-console-of-an-exe-file-created-with-pyinstaller-in-tkinter/)  
35. Using PyInstaller, 访问时间为 八月 22, 2025， [https://pyinstaller.org/en/v3.4/usage.html](https://pyinstaller.org/en/v3.4/usage.html)  
36. Using PyInstaller, 访问时间为 八月 22, 2025， [https://pyinstaller.org/en/v4.1/usage.html](https://pyinstaller.org/en/v4.1/usage.html)  
37. Creating an Executable with No Console : r/nicegui \- Reddit, 访问时间为 八月 22, 2025， [https://www.reddit.com/r/nicegui/comments/1231mce/creating\_an\_executable\_with\_no\_console/](https://www.reddit.com/r/nicegui/comments/1231mce/creating_an_executable_with_no_console/)  
38. How to self-sign a Windows executable created with Pyinstaller \- GitHub Gist, 访问时间为 八月 22, 2025， [https://gist.github.com/PaulCreusy/7fade8d5a8026f2228a97d31343b335e](https://gist.github.com/PaulCreusy/7fade8d5a8026f2228a97d31343b335e)  
39. prod3v3loper/python-mac-app: 🛠️ Developing macOS app \- GitHub, 访问时间为 八月 22, 2025， [https://github.com/prod3v3loper/python-mac-app](https://github.com/prod3v3loper/python-mac-app)  
40. OS X Code Signing Pyinstaller.md \- GitHub Gist, 访问时间为 八月 22, 2025， [https://gist.github.com/txoof/0636835d3cc65245c6288b2374799c43](https://gist.github.com/txoof/0636835d3cc65245c6288b2374799c43)  
41. Signing and notarizing a Python MacOS UI application, 访问时间为 八月 22, 2025， [https://haim.dev/posts/2020-08-08-python-macos-app/](https://haim.dev/posts/2020-08-08-python-macos-app/)