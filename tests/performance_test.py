#!/usr/bin/env python3
"""
CAE-LLM 性能基准测试

测试系统各组件的性能指标
"""

import time
import statistics
import concurrent.futures
import requests
import json
import sys
from pathlib import Path
from typing import List, Dict, Any

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root / "client-tools" / "common"))

from api_client import LLMAPIClient


class PerformanceBenchmark:
    """性能基准测试"""
    
    def __init__(self, llm_url: str = "http://localhost:8000"):
        """初始化"""
        self.llm_url = llm_url
        self.api_client = LLMAPIClient(llm_url)
        self.results = {}
    
    def test_llm_response_time(self, iterations: int = 10) -> Dict[str, float]:
        """测试LLM响应时间"""
        print(f"测试LLM响应时间 ({iterations} 次迭代)...")
        
        test_prompts = [
            "fix bug in authentication module",
            "add new user registration feature", 
            "update documentation for API",
            "refactor database connection code",
            "implement caching mechanism"
        ]
        
        response_times = []
        
        for i in range(iterations):
            prompt = test_prompts[i % len(test_prompts)]
            
            start_time = time.time()
            try:
                result = self.api_client.generate_text(prompt, "commit_message")
                end_time = time.time()
                
                if result:
                    response_times.append(end_time - start_time)
                    print(f"  迭代 {i+1}: {end_time - start_time:.2f}s")
                else:
                    print(f"  迭代 {i+1}: 失败")
                    
            except Exception as e:
                print(f"  迭代 {i+1}: 错误 - {str(e)}")
        
        if response_times:
            stats = {
                "average": statistics.mean(response_times),
                "median": statistics.median(response_times),
                "min": min(response_times),
                "max": max(response_times),
                "std_dev": statistics.stdev(response_times) if len(response_times) > 1 else 0,
                "success_rate": len(response_times) / iterations * 100
            }
        else:
            stats = {
                "average": 0, "median": 0, "min": 0, "max": 0, 
                "std_dev": 0, "success_rate": 0
            }
        
        self.results["llm_response_time"] = stats
        return stats
    
    def test_concurrent_requests(self, concurrent_users: int = 5, requests_per_user: int = 3) -> Dict[str, Any]:
        """测试并发请求性能"""
        print(f"测试并发请求 ({concurrent_users} 用户, 每用户 {requests_per_user} 请求)...")
        
        def make_requests(user_id: int) -> List[float]:
            """单个用户的请求"""
            times = []
            for i in range(requests_per_user):
                start_time = time.time()
                try:
                    result = self.api_client.generate_text(
                        f"user {user_id} request {i+1}",
                        "commit_message"
                    )
                    end_time = time.time()
                    
                    if result:
                        times.append(end_time - start_time)
                        
                except Exception as e:
                    print(f"  用户 {user_id} 请求 {i+1} 失败: {str(e)}")
            
            return times
        
        # 并发执行
        start_time = time.time()
        with concurrent.futures.ThreadPoolExecutor(max_workers=concurrent_users) as executor:
            futures = [executor.submit(make_requests, i) for i in range(concurrent_users)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        end_time = time.time()
        
        # 汇总结果
        all_times = []
        for user_times in results:
            all_times.extend(user_times)
        
        total_requests = concurrent_users * requests_per_user
        successful_requests = len(all_times)
        
        stats = {
            "total_time": end_time - start_time,
            "total_requests": total_requests,
            "successful_requests": successful_requests,
            "success_rate": successful_requests / total_requests * 100,
            "requests_per_second": successful_requests / (end_time - start_time),
            "average_response_time": statistics.mean(all_times) if all_times else 0,
            "concurrent_users": concurrent_users
        }
        
        self.results["concurrent_requests"] = stats
        return stats
    
    def test_different_task_types(self) -> Dict[str, Dict[str, float]]:
        """测试不同任务类型的性能"""
        print("测试不同任务类型性能...")
        
        task_configs = {
            "commit_message": {
                "prompt": "fix authentication bug in user login",
                "iterations": 5
            },
            "code_review": {
                "prompt": """
                def login(username, password):
                    if username == "admin" and password == "123":
                        return True
                    return False
                """,
                "iterations": 3  # 代码审查通常更耗时
            },
            "release_notes": {
                "prompt": """
                Rev 123: feat: add user management
                Rev 122: fix: resolve login issue  
                Rev 121: docs: update API guide
                """,
                "iterations": 2  # 发行说明生成最耗时
            }
        }
        
        task_results = {}
        
        for task_type, config in task_configs.items():
            print(f"  测试任务类型: {task_type}")
            times = []
            
            for i in range(config["iterations"]):
                start_time = time.time()
                try:
                    result = self.api_client.generate_text(
                        config["prompt"],
                        task_type
                    )
                    end_time = time.time()
                    
                    if result:
                        times.append(end_time - start_time)
                        print(f"    迭代 {i+1}: {end_time - start_time:.2f}s")
                    
                except Exception as e:
                    print(f"    迭代 {i+1}: 失败 - {str(e)}")
            
            if times:
                task_results[task_type] = {
                    "average": statistics.mean(times),
                    "min": min(times),
                    "max": max(times),
                    "success_rate": len(times) / config["iterations"] * 100
                }
            else:
                task_results[task_type] = {
                    "average": 0, "min": 0, "max": 0, "success_rate": 0
                }
        
        self.results["task_types"] = task_results
        return task_results
    
    def test_large_input_handling(self) -> Dict[str, Any]:
        """测试大输入处理能力"""
        print("测试大输入处理能力...")
        
        # 生成不同大小的测试输入
        base_content = "修复代码中的错误。\n" * 100
        input_sizes = [1, 5, 10, 20]  # KB
        
        results = {}
        
        for size_kb in input_sizes:
            # 生成指定大小的内容
            target_size = size_kb * 1024
            content = (base_content * (target_size // len(base_content) + 1))[:target_size]
            
            print(f"  测试输入大小: {size_kb}KB ({len(content)} 字符)")
            
            start_time = time.time()
            try:
                result = self.api_client.generate_text(content, "code_review")
                end_time = time.time()
                
                if result:
                    results[f"{size_kb}KB"] = {
                        "response_time": end_time - start_time,
                        "input_length": len(content),
                        "output_length": len(result),
                        "success": True
                    }
                    print(f"    响应时间: {end_time - start_time:.2f}s")
                else:
                    results[f"{size_kb}KB"] = {
                        "response_time": 0,
                        "input_length": len(content),
                        "output_length": 0,
                        "success": False
                    }
                    print(f"    失败")
                    
            except Exception as e:
                results[f"{size_kb}KB"] = {
                    "response_time": 0,
                    "input_length": len(content),
                    "output_length": 0,
                    "success": False,
                    "error": str(e)
                }
                print(f"    错误: {str(e)}")
        
        self.results["large_input"] = results
        return results
    
    def test_service_health_check(self) -> Dict[str, Any]:
        """测试服务健康检查性能"""
        print("测试服务健康检查性能...")
        
        times = []
        iterations = 20
        
        for i in range(iterations):
            start_time = time.time()
            try:
                healthy = self.api_client.health_check()
                end_time = time.time()
                
                times.append(end_time - start_time)
                print(f"  健康检查 {i+1}: {end_time - start_time:.3f}s ({'健康' if healthy else '异常'})")
                
            except Exception as e:
                print(f"  健康检查 {i+1}: 错误 - {str(e)}")
        
        if times:
            stats = {
                "average": statistics.mean(times),
                "min": min(times),
                "max": max(times),
                "success_rate": len(times) / iterations * 100
            }
        else:
            stats = {"average": 0, "min": 0, "max": 0, "success_rate": 0}
        
        self.results["health_check"] = stats
        return stats
    
    def generate_report(self) -> str:
        """生成性能测试报告"""
        report = []
        report.append("# CAE-LLM 性能基准测试报告")
        report.append(f"\n**测试时间**: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"**测试目标**: {self.llm_url}")
        report.append("")
        
        # LLM响应时间
        if "llm_response_time" in self.results:
            stats = self.results["llm_response_time"]
            report.append("## LLM响应时间性能")
            report.append(f"- **平均响应时间**: {stats['average']:.2f}s")
            report.append(f"- **最小响应时间**: {stats['min']:.2f}s")
            report.append(f"- **最大响应时间**: {stats['max']:.2f}s")
            report.append(f"- **成功率**: {stats['success_rate']:.1f}%")
            report.append(f"- **标准差**: {stats['std_dev']:.2f}s")
            report.append("")
        
        # 并发请求
        if "concurrent_requests" in self.results:
            stats = self.results["concurrent_requests"]
            report.append("## 并发请求性能")
            report.append(f"- **并发用户数**: {stats['concurrent_users']}")
            report.append(f"- **总请求数**: {stats['total_requests']}")
            report.append(f"- **成功请求数**: {stats['successful_requests']}")
            report.append(f"- **成功率**: {stats['success_rate']:.1f}%")
            report.append(f"- **每秒请求数**: {stats['requests_per_second']:.2f}")
            report.append(f"- **平均响应时间**: {stats['average_response_time']:.2f}s")
            report.append("")
        
        # 任务类型性能
        if "task_types" in self.results:
            report.append("## 不同任务类型性能")
            for task_type, stats in self.results["task_types"].items():
                report.append(f"### {task_type}")
                report.append(f"- **平均时间**: {stats['average']:.2f}s")
                report.append(f"- **最短时间**: {stats['min']:.2f}s") 
                report.append(f"- **最长时间**: {stats['max']:.2f}s")
                report.append(f"- **成功率**: {stats['success_rate']:.1f}%")
                report.append("")
        
        # 大输入处理
        if "large_input" in self.results:
            report.append("## 大输入处理能力")
            for size, stats in self.results["large_input"].items():
                report.append(f"### {size}")
                if stats["success"]:
                    report.append(f"- **响应时间**: {stats['response_time']:.2f}s")
                    report.append(f"- **输入长度**: {stats['input_length']} 字符")
                    report.append(f"- **输出长度**: {stats['output_length']} 字符")
                else:
                    report.append(f"- **状态**: 失败")
                    if "error" in stats:
                        report.append(f"- **错误**: {stats['error']}")
                report.append("")
        
        # 健康检查
        if "health_check" in self.results:
            stats = self.results["health_check"]
            report.append("## 健康检查性能")
            report.append(f"- **平均时间**: {stats['average']:.3f}s")
            report.append(f"- **最短时间**: {stats['min']:.3f}s")
            report.append(f"- **最长时间**: {stats['max']:.3f}s")
            report.append(f"- **成功率**: {stats['success_rate']:.1f}%")
            report.append("")
        
        # 性能评估
        report.append("## 性能评估")
        if "llm_response_time" in self.results:
            avg_time = self.results["llm_response_time"]["average"]
            if avg_time < 5:
                report.append("✅ **响应时间**: 优秀 (< 5s)")
            elif avg_time < 15:
                report.append("⚠️ **响应时间**: 良好 (5-15s)")
            else:
                report.append("❌ **响应时间**: 需要优化 (> 15s)")
        
        if "concurrent_requests" in self.results:
            success_rate = self.results["concurrent_requests"]["success_rate"]
            if success_rate >= 95:
                report.append("✅ **并发性能**: 优秀 (≥ 95%)")
            elif success_rate >= 80:
                report.append("⚠️ **并发性能**: 良好 (80-95%)")
            else:
                report.append("❌ **并发性能**: 需要优化 (< 80%)")
        
        report.append("")
        report.append("---")
        report.append("*报告由CAE-LLM性能基准测试工具自动生成*")
        
        return "\n".join(report)
    
    def run_all_tests(self):
        """运行所有性能测试"""
        print("=== CAE-LLM 性能基准测试 ===")
        print(f"目标服务: {self.llm_url}")
        print()
        
        # 检查服务可用性
        try:
            if not self.api_client.health_check():
                print("❌ LLM服务不健康，取消性能测试")
                return False
        except Exception as e:
            print(f"❌ 无法连接到LLM服务: {str(e)}")
            return False
        
        print("✅ LLM服务健康，开始性能测试...")
        print()
        
        # 运行各项测试
        try:
            self.test_service_health_check()
            print()
            
            self.test_llm_response_time()
            print()
            
            self.test_different_task_types()
            print()
            
            self.test_concurrent_requests()
            print()
            
            self.test_large_input_handling()
            print()
            
            return True
            
        except Exception as e:
            print(f"❌ 性能测试过程中出现错误: {str(e)}")
            return False


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="CAE-LLM性能基准测试")
    parser.add_argument("--url", default="http://localhost:8000", help="LLM服务URL")
    parser.add_argument("--output", help="报告输出文件")
    parser.add_argument("--verbose", action="store_true", help="详细输出")
    
    args = parser.parse_args()
    
    # 创建基准测试实例
    benchmark = PerformanceBenchmark(args.url)
    
    # 运行测试
    success = benchmark.run_all_tests()
    
    if success:
        # 生成报告
        report = benchmark.generate_report()
        
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(report)
            print(f"📊 性能报告已保存到: {args.output}")
        else:
            print("📊 性能测试报告:")
            print("=" * 50)
            print(report)
        
        print("\n🎉 性能基准测试完成！")
        return 0
    else:
        print("\n❌ 性能基准测试失败！")
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(main())