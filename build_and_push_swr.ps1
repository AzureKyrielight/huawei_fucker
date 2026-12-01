<#
.SYNOPSIS
    本地 Windows Docker Desktop 一键跨平台构建 ARM64 镜像并推送至华为云 SWR（西南-贵阳一）
.EXAMPLE
    .\build_and_push_swr.ps1 -SwrOrg "你的组织名" -Tag "v1.0.1"
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$SwrOrg,

    [string]$ImageName = "helloagents-ai-town",
    [string]$Tag = ("v1.0." + (Get-Date -Format "MMddHHmm")),
    [string]$Registry = "swr.cn-southwest-2.myhuaweicloud.com"
)

$ErrorActionPreference = "Stop"
$FullImage = "${Registry}/${SwrOrg}/${ImageName}:${Tag}"

Write-Host "==> 目标镜像 (非 latest, ARM64): $FullImage" -ForegroundColor Cyan

# 检查 Docker Desktop 是否已启动
docker info | Out-Null

# 使用 buildx 跨平台构建 linux/arm64，并关闭 provenance/sbom 转为传统 Docker v2 镜像格式以兼容 SWR 基础版
Write-Host "==> 开始跨平台构建 linux/arm64 镜像..." -ForegroundColor Yellow
docker buildx build `
    --platform linux/arm64 `
    --provenance=false `
    --sbom=false `
    --output type=docker `
    --build-arg PIP_INDEX_URL=https://repo.huaweicloud.com/repository/pypi/simple `
    -t $FullImage `
    "$PSScriptRoot\backend"

Write-Host "==> 校验镜像架构..." -ForegroundColor Yellow
docker inspect --format='Architecture={{.Architecture}} OS={{.Os}}' $FullImage

Write-Host "==> 推送到华为云 SWR（如未登录请先执行 SWR 控制台复制的 docker login 指令）..." -ForegroundColor Yellow
docker push $FullImage

Write-Host "✅ 推送成功！请在 AgentArts 控制台选择镜像：$FullImage" -ForegroundColor Green
