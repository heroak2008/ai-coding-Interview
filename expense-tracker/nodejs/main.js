import { CsvLoader } from './storage/csvLoader.js';
import { analyze } from './services/analyzer.js';

/**
 * expense-tracker — 记账分析命令行工具。
 * 基线入口已完整实现。候选人需按 L1/L2/L3 扩展命令行参数。
 */
function main() {
  const args = process.argv.slice(2);

  if (args.length < 1 || args[0] !== 'analyze') {
    console.error('Usage: node main.js analyze --input <csv-file>');
    process.exit(1);
  }

  let inputFile = null;
  for (let i = 1; i < args.length; i++) {
    if (args[i] === '--input' && i + 1 < args.length) {
      inputFile = args[i + 1];
      i++;
    }
  }

  if (!inputFile) {
    console.error('Error: --input is required');
    process.exit(1);
  }

  try {
    const loader = new CsvLoader(inputFile);
    const expenses = loader.load();
    const result = analyze(expenses);
    console.log(JSON.stringify(result, null, 2));
  } catch (e) {
    console.error(`错误: ${e.message}`);
    process.exit(1);
  }
}

main();