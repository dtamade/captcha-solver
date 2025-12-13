"""
验证码求解服务压力测试

使用方法:
    # 单用户测试 (10 并发, 50 任务)
    python tests/load_test.py --api-key YOUR_KEY -c 10 -n 50

    # 多用户测试 (自动创建 10 个用户, 每用户 5 任务)
    python tests/load_test.py --multi-user 10 --tasks-per-user 5 -c 20

    # 仅测试 API 响应 (不等待求解完成)
    python tests/load_test.py --api-key YOUR_KEY --mode submit-only

    # 清理测试用户
    python tests/load_test.py --cleanup
"""

import argparse
import asyncio
import time
import statistics
from dataclasses import dataclass, field
from typing import Literal

import httpx
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.live import Live


# 测试配置
DEFAULT_API_URL = "http://localhost:8000"
DEFAULT_SITEKEY = "6Le-wvkSAAAAAPBMRTvw0Q4Muexq9bi0DJwx_mJ-"  # Google Demo
DEFAULT_DOMAIN = "https://www.google.com"


@dataclass
class TaskResult:
    """单个任务结果"""
    task_id: str | None = None
    user_id: str | None = None  # 用户标识
    success: bool = False
    error: str | None = None
    submit_time: float = 0  # 提交耗时 (秒)
    solve_time: float = 0   # 求解耗时 (秒)
    total_time: float = 0   # 总耗时 (秒)


@dataclass
class LoadTestStats:
    """压测统计"""
    total_tasks: int = 0
    completed: int = 0
    failed: int = 0
    errors: list[str] = field(default_factory=list)
    
    submit_times: list[float] = field(default_factory=list)
    solve_times: list[float] = field(default_factory=list)
    total_times: list[float] = field(default_factory=list)
    
    start_time: float = 0
    end_time: float = 0
    
    @property
    def success_rate(self) -> float:
        if self.total_tasks == 0:
            return 0
        return self.completed / self.total_tasks * 100
    
    @property
    def duration(self) -> float:
        return self.end_time - self.start_time
    
    @property
    def throughput(self) -> float:
        if self.duration == 0:
            return 0
        return self.completed / self.duration * 60  # 每分钟完成数
    
    def add_result(self, result: TaskResult):
        self.total_tasks += 1
        if result.success:
            self.completed += 1
            self.submit_times.append(result.submit_time)
            self.solve_times.append(result.solve_time)
            self.total_times.append(result.total_time)
        else:
            self.failed += 1
            if result.error:
                self.errors.append(result.error)


class LoadTester:
    """压测执行器"""
    
    def __init__(
        self,
        api_url: str,
        api_key: str,
        sitekey: str = DEFAULT_SITEKEY,
        domain: str = DEFAULT_DOMAIN,
        is_enterprise: bool = False,
    ):
        self.api_url = api_url.rstrip("/")
        self.api_key = api_key
        self.sitekey = sitekey
        self.domain = domain
        self.is_enterprise = is_enterprise
        self.console = Console()
        self.stats = LoadTestStats()
    
    async def submit_task(self, client: httpx.AsyncClient) -> tuple[str | None, float, str | None]:
        """提交任务，返回 (task_id, 耗时, 错误)"""
        start = time.time()
        try:
            resp = await client.post(
                f"{self.api_url}/api/createTask",
                json={
                    "clientKey": self.api_key,
                    "task": {
                        "type": "RecaptchaV2TaskProxyless",
                        "websiteKey": self.sitekey,
                        "websiteDomain": self.domain,
                        "isEnterprise": self.is_enterprise,
                    }
                },
                timeout=30,
            )
            elapsed = time.time() - start
            data = resp.json()
            
            if data.get("errorId", 0) != 0:
                return None, elapsed, data.get("errorCode", "UNKNOWN_ERROR")
            
            return data.get("taskId"), elapsed, None
            
        except Exception as e:
            return None, time.time() - start, str(e)
    
    async def wait_for_result(
        self, 
        client: httpx.AsyncClient, 
        task_id: str,
        timeout: int = 180,
        poll_interval: int = 3,
    ) -> tuple[bool, float, str | None]:
        """等待任务完成，返回 (成功, 耗时, 错误)"""
        start = time.time()
        deadline = start + timeout
        
        while time.time() < deadline:
            try:
                resp = await client.post(
                    f"{self.api_url}/api/getTaskResult",
                    json={
                        "clientKey": self.api_key,
                        "taskId": task_id,
                    },
                    timeout=10,
                )
                data = resp.json()
                
                if data.get("errorId", 0) != 0:
                    return False, time.time() - start, data.get("errorCode")
                
                status = data.get("status")
                if status == "ready":
                    return True, time.time() - start, None
                elif status == "processing":
                    await asyncio.sleep(poll_interval)
                else:
                    return False, time.time() - start, f"Unknown status: {status}"
                    
            except Exception as e:
                return False, time.time() - start, str(e)
        
        return False, timeout, "TIMEOUT"
    
    async def run_single_task(self, client: httpx.AsyncClient, wait_result: bool = True) -> TaskResult:
        """执行单个任务"""
        result = TaskResult()
        task_start = time.time()
        
        # 1. 提交任务
        task_id, submit_time, error = await self.submit_task(client)
        result.submit_time = submit_time
        
        if error:
            result.error = f"Submit failed: {error}"
            result.total_time = time.time() - task_start
            return result
        
        result.task_id = task_id
        
        if not wait_result:
            result.success = True
            result.total_time = submit_time
            return result
        
        # 2. 等待结果
        success, solve_time, error = await self.wait_for_result(client, task_id)
        result.solve_time = solve_time
        result.success = success
        result.error = error
        result.total_time = time.time() - task_start
        
        return result
    
    async def run_load_test(
        self,
        concurrent: int = 10,
        total_tasks: int = 50,
        mode: Literal["full", "submit-only"] = "full",
    ):
        """运行压测"""
        wait_result = mode == "full"
        semaphore = asyncio.Semaphore(concurrent)
        
        self.console.print(f"\n[bold cyan]🚀 开始压测[/bold cyan]")
        self.console.print(f"   API: {self.api_url}")
        self.console.print(f"   并发数: {concurrent}")
        self.console.print(f"   总任务数: {total_tasks}")
        self.console.print(f"   模式: {'完整流程' if wait_result else '仅提交'}")
        self.console.print()
        
        async def run_with_semaphore(client: httpx.AsyncClient, progress, task_id):
            async with semaphore:
                result = await self.run_single_task(client, wait_result)
                self.stats.add_result(result)
                progress.advance(task_id)
                return result
        
        self.stats.start_time = time.time()
        
        async with httpx.AsyncClient() as client:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TaskProgressColumn(),
                console=self.console,
            ) as progress:
                task_id = progress.add_task(
                    f"[cyan]执行中...", 
                    total=total_tasks
                )
                
                tasks = [
                    run_with_semaphore(client, progress, task_id)
                    for _ in range(total_tasks)
                ]
                await asyncio.gather(*tasks)
        
        self.stats.end_time = time.time()
        self.print_results()
    
    def print_results(self):
        """打印测试结果"""
        self.console.print("\n" + "=" * 60)
        self.console.print("[bold green]📊 压测结果[/bold green]")
        self.console.print("=" * 60)
        
        # 基础统计
        table = Table(show_header=False, box=None)
        table.add_column("指标", style="cyan")
        table.add_column("值", style="white")
        
        table.add_row("总任务数", str(self.stats.total_tasks))
        table.add_row("成功", f"[green]{self.stats.completed}[/green]")
        table.add_row("失败", f"[red]{self.stats.failed}[/red]")
        table.add_row("成功率", f"{self.stats.success_rate:.1f}%")
        table.add_row("总耗时", f"{self.stats.duration:.1f}s")
        table.add_row("吞吐量", f"[bold]{self.stats.throughput:.1f}[/bold] 任务/分钟")
        
        self.console.print(table)
        
        # 时间统计
        if self.stats.total_times:
            self.console.print("\n[bold]⏱️ 响应时间统计[/bold]")
            
            time_table = Table()
            time_table.add_column("阶段")
            time_table.add_column("最小", justify="right")
            time_table.add_column("最大", justify="right")
            time_table.add_column("平均", justify="right")
            time_table.add_column("P50", justify="right")
            time_table.add_column("P95", justify="right")
            
            def format_stats(times: list[float]) -> tuple:
                if not times:
                    return ("-", "-", "-", "-", "-")
                sorted_times = sorted(times)
                return (
                    f"{min(times):.2f}s",
                    f"{max(times):.2f}s",
                    f"{statistics.mean(times):.2f}s",
                    f"{sorted_times[len(sorted_times)//2]:.2f}s",
                    f"{sorted_times[int(len(sorted_times)*0.95)]:.2f}s",
                )
            
            time_table.add_row("提交", *format_stats(self.stats.submit_times))
            time_table.add_row("求解", *format_stats(self.stats.solve_times))
            time_table.add_row("总计", *format_stats(self.stats.total_times))
            
            self.console.print(time_table)
        
        # 错误统计
        if self.stats.errors:
            self.console.print(f"\n[bold red]❌ 错误列表 (前10个)[/bold red]")
            for err in self.stats.errors[:10]:
                self.console.print(f"   • {err}")


class MultiUserLoadTester:
    """多用户压测执行器"""
    
    def __init__(
        self,
        api_url: str,
        sitekey: str = DEFAULT_SITEKEY,
        domain: str = DEFAULT_DOMAIN,
        is_enterprise: bool = False,
    ):
        self.api_url = api_url.rstrip("/")
        self.sitekey = sitekey
        self.domain = domain
        self.is_enterprise = is_enterprise
        self.console = Console()
        self.stats = LoadTestStats()
        self.users: list[dict] = []  # {email, password, api_key}
    
    async def create_test_users(self, client: httpx.AsyncClient, count: int) -> list[dict]:
        """创建测试用户"""
        users = []
        self.console.print(f"[cyan]创建 {count} 个测试用户...[/cyan]")
        
        for i in range(count):
            email = f"loadtest_{int(time.time())}_{i}@test.local"
            password = "TestPass123!"
            
            # 1. 注册
            try:
                resp = await client.post(
                    f"{self.api_url}/auth/register",
                    json={"email": email, "password": password},
                    timeout=10,
                )
                if resp.status_code not in (200, 201):
                    self.console.print(f"[red]注册失败: {resp.text}[/red]")
                    continue
            except Exception as e:
                self.console.print(f"[red]注册异常: {e}[/red]")
                continue
            
            # 2. 登录获取 token
            try:
                resp = await client.post(
                    f"{self.api_url}/auth/jwt/login",
                    data={"username": email, "password": password},
                    timeout=10,
                )
                if resp.status_code != 200:
                    self.console.print(f"[red]登录失败: {resp.text}[/red]")
                    continue
                token = resp.json().get("access_token")
            except Exception as e:
                self.console.print(f"[red]登录异常: {e}[/red]")
                continue
            
            # 3. 获取 API Key
            try:
                resp = await client.get(
                    f"{self.api_url}/user/api-key",
                    headers={"Authorization": f"Bearer {token}"},
                    timeout=10,
                )
                if resp.status_code != 200:
                    self.console.print(f"[red]获取 API Key 失败: {resp.text}[/red]")
                    continue
                api_key = resp.json().get("apiKey")
            except Exception as e:
                self.console.print(f"[red]获取 API Key 异常: {e}[/red]")
                continue
            
            # 4. 充值 (测试用)
            try:
                resp = await client.post(
                    f"{self.api_url}/payment/deposit",
                    headers={"Authorization": f"Bearer {token}"},
                    json={"amount": 100.0, "payment_method": "test"},
                    timeout=10,
                )
            except:
                pass  # 充值失败不影响测试
            
            users.append({
                "email": email,
                "password": password,
                "api_key": api_key,
                "token": token,
            })
        
        self.console.print(f"[green]成功创建 {len(users)} 个用户[/green]")
        return users
    
    async def submit_task_as_user(
        self, 
        client: httpx.AsyncClient, 
        api_key: str,
        user_id: str,
    ) -> tuple[str | None, float, str | None]:
        """以指定用户身份提交任务"""
        start = time.time()
        try:
            resp = await client.post(
                f"{self.api_url}/api/createTask",
                json={
                    "clientKey": api_key,
                    "task": {
                        "type": "RecaptchaV2TaskProxyless",
                        "websiteKey": self.sitekey,
                        "websiteDomain": self.domain,
                        "isEnterprise": self.is_enterprise,
                    }
                },
                timeout=30,
            )
            elapsed = time.time() - start
            data = resp.json()
            
            if data.get("errorId", 0) != 0:
                return None, elapsed, data.get("errorCode", "UNKNOWN_ERROR")
            
            return data.get("taskId"), elapsed, None
            
        except Exception as e:
            return None, time.time() - start, str(e)
    
    async def wait_for_result(
        self, 
        client: httpx.AsyncClient, 
        api_key: str,
        task_id: str,
        timeout: int = 180,
    ) -> tuple[bool, float, str | None]:
        """等待任务完成"""
        start = time.time()
        deadline = start + timeout
        
        while time.time() < deadline:
            try:
                resp = await client.post(
                    f"{self.api_url}/api/getTaskResult",
                    json={"clientKey": api_key, "taskId": task_id},
                    timeout=10,
                )
                data = resp.json()
                
                if data.get("errorId", 0) != 0:
                    return False, time.time() - start, data.get("errorCode")
                
                status = data.get("status")
                if status == "ready":
                    return True, time.time() - start, None
                elif status == "processing":
                    await asyncio.sleep(3)
                else:
                    return False, time.time() - start, f"Unknown status: {status}"
                    
            except Exception as e:
                return False, time.time() - start, str(e)
        
        return False, timeout, "TIMEOUT"
    
    async def run_single_task(
        self, 
        client: httpx.AsyncClient, 
        user: dict,
        wait_result: bool = True,
    ) -> TaskResult:
        """执行单个任务"""
        result = TaskResult(user_id=user["email"])
        task_start = time.time()
        
        # 1. 提交任务
        task_id, submit_time, error = await self.submit_task_as_user(
            client, user["api_key"], user["email"]
        )
        result.submit_time = submit_time
        
        if error:
            result.error = f"Submit failed: {error}"
            result.total_time = time.time() - task_start
            return result
        
        result.task_id = task_id
        
        if not wait_result:
            result.success = True
            result.total_time = submit_time
            return result
        
        # 2. 等待结果
        success, solve_time, error = await self.wait_for_result(
            client, user["api_key"], task_id
        )
        result.solve_time = solve_time
        result.success = success
        result.error = error
        result.total_time = time.time() - task_start
        
        return result
    
    async def run_multi_user_test(
        self,
        num_users: int = 10,
        tasks_per_user: int = 5,
        concurrent: int = 20,
        mode: Literal["full", "submit-only"] = "full",
    ):
        """运行多用户压测"""
        wait_result = mode == "full"
        total_tasks = num_users * tasks_per_user
        
        self.console.print(f"\n[bold cyan]🚀 多用户压测[/bold cyan]")
        self.console.print(f"   API: {self.api_url}")
        self.console.print(f"   用户数: {num_users}")
        self.console.print(f"   每用户任务数: {tasks_per_user}")
        self.console.print(f"   总任务数: {total_tasks}")
        self.console.print(f"   并发数: {concurrent}")
        self.console.print(f"   模式: {'完整流程' if wait_result else '仅提交'}")
        self.console.print()
        
        async with httpx.AsyncClient() as client:
            # 1. 创建测试用户
            self.users = await self.create_test_users(client, num_users)
            
            if not self.users:
                self.console.print("[red]没有可用的测试用户[/red]")
                return
            
            # 2. 构建任务列表 (均匀分配给每个用户)
            task_assignments = []
            for _ in range(tasks_per_user):
                for user in self.users:
                    task_assignments.append(user)
            
            # 3. 执行压测
            semaphore = asyncio.Semaphore(concurrent)
            
            async def run_with_semaphore(user: dict, progress, progress_task):
                async with semaphore:
                    result = await self.run_single_task(client, user, wait_result)
                    self.stats.add_result(result)
                    progress.advance(progress_task)
                    return result
            
            self.stats.start_time = time.time()
            
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TaskProgressColumn(),
                console=self.console,
            ) as progress:
                progress_task = progress.add_task(
                    f"[cyan]执行中 ({num_users} 用户)...", 
                    total=len(task_assignments)
                )
                
                tasks = [
                    run_with_semaphore(user, progress, progress_task)
                    for user in task_assignments
                ]
                await asyncio.gather(*tasks)
            
            self.stats.end_time = time.time()
            self.print_results(num_users)
    
    def print_results(self, num_users: int):
        """打印测试结果"""
        console = self.console
        stats = self.stats
        
        console.print("\n" + "=" * 60)
        console.print("[bold green]📊 多用户压测结果[/bold green]")
        console.print("=" * 60)
        
        # 基础统计
        table = Table(show_header=False, box=None)
        table.add_column("指标", style="cyan")
        table.add_column("值", style="white")
        
        table.add_row("用户数", str(num_users))
        table.add_row("总任务数", str(stats.total_tasks))
        table.add_row("成功", f"[green]{stats.completed}[/green]")
        table.add_row("失败", f"[red]{stats.failed}[/red]")
        table.add_row("成功率", f"{stats.success_rate:.1f}%")
        table.add_row("总耗时", f"{stats.duration:.1f}s")
        table.add_row("吞吐量", f"[bold]{stats.throughput:.1f}[/bold] 任务/分钟")
        table.add_row("平均每用户", f"{stats.completed / num_users:.1f} 任务")
        
        console.print(table)
        
        # 时间统计
        if stats.total_times:
            console.print("\n[bold]⏱️ 响应时间统计[/bold]")
            
            time_table = Table()
            time_table.add_column("阶段")
            time_table.add_column("最小", justify="right")
            time_table.add_column("最大", justify="right")
            time_table.add_column("平均", justify="right")
            time_table.add_column("P50", justify="right")
            time_table.add_column("P95", justify="right")
            
            def format_stats(times: list[float]) -> tuple:
                if not times:
                    return ("-", "-", "-", "-", "-")
                sorted_times = sorted(times)
                p95_idx = min(int(len(sorted_times) * 0.95), len(sorted_times) - 1)
                return (
                    f"{min(times):.2f}s",
                    f"{max(times):.2f}s",
                    f"{statistics.mean(times):.2f}s",
                    f"{sorted_times[len(sorted_times)//2]:.2f}s",
                    f"{sorted_times[p95_idx]:.2f}s",
                )
            
            time_table.add_row("提交", *format_stats(stats.submit_times))
            time_table.add_row("求解", *format_stats(stats.solve_times))
            time_table.add_row("总计", *format_stats(stats.total_times))
            
            console.print(time_table)
        
        # 错误统计
        if stats.errors:
            console.print(f"\n[bold red]❌ 错误列表 (前10个)[/bold red]")
            for err in stats.errors[:10]:
                console.print(f"   • {err}")


async def main():
    parser = argparse.ArgumentParser(description="验证码求解服务压力测试")
    parser.add_argument("--api-url", default=DEFAULT_API_URL, help="API 地址")
    parser.add_argument("--api-key", help="API Key (单用户模式)")
    parser.add_argument("--concurrent", "-c", type=int, default=10, help="并发数")
    parser.add_argument("--total", "-n", type=int, default=50, help="总任务数 (单用户模式)")
    parser.add_argument(
        "--mode", 
        choices=["full", "submit-only"], 
        default="full",
        help="测试模式: full=完整流程, submit-only=仅测试提交"
    )
    parser.add_argument("--sitekey", default=DEFAULT_SITEKEY, help="reCAPTCHA sitekey")
    parser.add_argument("--domain", default=DEFAULT_DOMAIN, help="网站域名")
    parser.add_argument("--enterprise", action="store_true", help="是否为 Enterprise 版本")
    
    # 多用户模式参数
    parser.add_argument("--multi-user", "-m", type=int, help="多用户模式: 用户数量")
    parser.add_argument("--tasks-per-user", "-t", type=int, default=5, help="每个用户的任务数")
    
    args = parser.parse_args()
    
    if args.multi_user:
        # 多用户模式
        tester = MultiUserLoadTester(
            api_url=args.api_url,
            sitekey=args.sitekey,
            domain=args.domain,
            is_enterprise=args.enterprise,
        )
        await tester.run_multi_user_test(
            num_users=args.multi_user,
            tasks_per_user=args.tasks_per_user,
            concurrent=args.concurrent,
            mode=args.mode,
        )
    else:
        # 单用户模式
        if not args.api_key:
            print("错误: 单用户模式需要提供 --api-key")
            return
        
        tester = LoadTester(
            api_url=args.api_url,
            api_key=args.api_key,
            sitekey=args.sitekey,
            domain=args.domain,
            is_enterprise=args.enterprise,
        )
        await tester.run_load_test(
            concurrent=args.concurrent,
            total_tasks=args.total,
            mode=args.mode,
        )


if __name__ == "__main__":
    asyncio.run(main())
