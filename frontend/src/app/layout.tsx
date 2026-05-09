import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "数据结构学习包",
  description: "个性化数据结构学习工作台",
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

