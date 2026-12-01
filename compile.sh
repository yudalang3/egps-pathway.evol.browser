#!/bin/bash
# 编译脚本 - 包含资源文件复制
# 用法: ./compile.sh [输出目录]

set -e

echo "========================================="
echo "eGPS Pathway Browser 编译脚本"
echo "========================================="
echo ""

# 1. 清理默认开发输出，或使用调用者提供的新目录
output_dir="${1:-out/production/egps-pathway.evol.browser}"
echo "🧹 清理旧的编译输出..."
if [ "$#" -eq 0 ]; then
    rm -rf out/production/egps-pathway.evol.browser
elif [ -e "$output_dir" ]; then
    echo "输出目录已存在: $output_dir" >&2
    exit 1
fi
mkdir -p "$output_dir"

# 2. 编译 Java 源代码
echo "☕ 编译 Java 源代码..."
source_list="$(mktemp)"
trap 'rm -f -- "$source_list"' EXIT
find src/api src/module -type f -name '*.java' | sort | while IFS= read -r file; do
    escaped="${file//\\/\\\\}"
    escaped="${escaped//\"/\\\"}"
    printf '"%s"\n' "$escaped"
done > "$source_list"
if [ ! -s "$source_list" ]; then
    echo "❌ 未找到任何 Java 源文件" >&2
    exit 1
fi
javac -encoding UTF-8 \
      -d "$output_dir" \
      -cp "${EGPS_DEPENDENCIES:-dependency-egps}/*" \
      "@$source_list"

if [ $? -eq 0 ]; then
    echo "✅ Java 编译成功"
else
    echo "❌ Java 编译失败"
    exit 1
fi

# 3. 复制资源文件
echo ""
echo "📦 复制资源文件（图标、配置等）..."

resource_count=0
find src/module -type f \( \
    -name "*.svg" -o \
    -name "*.png" -o \
    -name "*.jpg" -o \
    -name "*.gif" -o \
    -name "*.ico" -o \
    -name "*.txt" -o \
    -name "*.properties" -o \
    -name "*.xml" -o \
    -name "*.json" -o \
    -name "*.html" -o \
    -name "*.fas" -o \
    -name "*.fasta" -o \
    -name "*.fa" -o \
    -name "*.nwk" -o \
    -name "*.tpv" -o \
    -name "*.pptx" -o \
    -name "*.xlsx" -o \
    -name "*.tsv" \
\) | while read file; do
    # 构建目标路径
    target="$output_dir/${file#src/}"
    # 创建目标目录
    mkdir -p "$(dirname "$target")"
    # 复制文件
    cp "$file" "$target"
    resource_count=$((resource_count + 1))
done

echo "✅ 资源文件复制完成"
mkdir -p "$output_dir/META-INF"
cp LICENSE NOTICE "$output_dir/META-INF/"

# 4. 统计编译结果
echo ""
echo "========================================="
echo "📊 编译统计"
echo "========================================="
echo "Java 类文件: $(find "$output_dir" -name "*.class" | wc -l) 个"
echo "资源文件: $(find "$output_dir" -type f \( -name "*.svg" -o -name "*.png" -o -name "*.jpg" -o -name "*.gif" -o -name "*.ico" -o -name "*.txt" -o -name "*.properties" -o -name "*.html" -o -name "*.fas" \) | wc -l) 个"
echo "  - 图标: $(find "$output_dir" -type f \( -name "*.svg" -o -name "*.png" -o -name "*.jpg" -o -name "*.gif" -o -name "*.ico" \) | wc -l) 个"
echo "  - HTML手册: $(find "$output_dir" -name "*.html" | wc -l) 个"
echo "  - 数据文件: $(find "$output_dir" -name "*.fas" | wc -l) 个"
echo ""
echo "✅ 编译完成！"
echo ""
echo "运行命令："
echo "  开发模式: java -cp \"out/production/egps-pathway.evol.browser:dependency-egps/*\" -Xmx12g @eGPS.args egps2.Launcher4Dev"
echo "  生产模式: java -cp \"out/production/egps-pathway.evol.browser:dependency-egps/*\" -Xmx12g @eGPS.args egps2.Launcher"
echo ""
