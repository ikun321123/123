import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "数据结构个性化学习系统",
  description: "面向中国比赛展示的个性化学习工作台，结合 RAG 与多智能体编排实现动态学习闭环。",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
