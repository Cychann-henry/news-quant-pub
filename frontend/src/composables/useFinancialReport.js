// composables/useFinancialReport.js
import { ref } from 'vue';

/**
 * 从记录中查找不晚于目标日期的最新一条记录
 */
function findLatestRecord(records, targetDateStr, dateKey) {
  if (!records || records.length === 0) return null;
  // Make sure not to modify the original array
  const sorted = [...records].sort((a, b) => new Date(a[dateKey]) - new Date(b[dateKey]));
  const target = new Date(targetDateStr);
  
  let latestRecord = null;
  for (const record of sorted) {
    if (new Date(record[dateKey]) <= target) {
      latestRecord = record;
    } else {
      // Since the array is sorted, once the date exceeds the target, no subsequent ones can match
      break;
    }
  }
  return latestRecord;
}

/**
 * 根据精确的日期字符串查找记录
 */
function findRecordByDate(records, targetDateStr, dateKey) {
  if (!records || !targetDateStr || records.length === 0) return null;
  return records.find(r => r[dateKey] === targetDateStr) || null;
}

/**
 * 公司财务报告处理模块
 */
export function useFinancialReport(companyComprehensiveData) {
  // Used to store the final processed data for the modal display
  const processedReport = ref(null);
  const isProcessing = ref(false);

  /**
   * Process and generate a financial report based on the given date
   * @param {String} selectedDate - The date selected by clicking on the chart
   */
  const processReportForDate = (selectedDate) => {
    isProcessing.value = true;
    processedReport.value = null; // Clear before processing

    // Use setTimeout to ensure time-consuming calculations are done after the modal is displayed, avoiding lag
    setTimeout(() => {
        const allData = companyComprehensiveData.value;
        if (!allData) {
            processedReport.value = { report_date: selectedDate, details: {} };
            isProcessing.value = false;
            return;
        }

        let reportDate = null;
        let baseReport = null;
        
        // Define the report types to search and their corresponding date keys
        const reportsToSearch = [
            { key: 'balance_sheet', dateKey: 'jzrq' },
            { key: 'income_statement', dateKey: 'jzrq' },
            { key: 'financial_ratios', dateKey: 'jzrq' },
            { key: 'financial_indicators', dateKey: 'date' }
        ];

        // Iterate to find the latest report base date
        for (const report of reportsToSearch) {
            baseReport = findLatestRecord(allData[report.key], selectedDate, report.dateKey);
            if (baseReport) {
                reportDate = baseReport[report.dateKey];
                break; // Finding one is enough to determine the base date
            }
        }

        if (!reportDate) {
            // If no historical reports are found, only display company details
            processedReport.value = { 
                report_date: `截至 ${selectedDate}`, 
                details: allData.details || {} 
            };
            isProcessing.value = false;
            return;
        }

        // Accurately find all reports based on the base date
        processedReport.value = {
            report_date: reportDate,
            details: allData.details,
            balance_sheet: findRecordByDate(allData.balance_sheet, reportDate, 'jzrq'),
            income_statement: findRecordByDate(allData.income_statement, reportDate, 'jzrq'),
            cash_flow_statement: findRecordByDate(allData.cash_flow_statement, reportDate, 'jzrq'),
            financial_ratios: findRecordByDate(allData.financial_ratios, reportDate, 'jzrq'),
            financial_indicators: findRecordByDate(allData.financial_indicators, reportDate, 'date'),
            // Capital structure is usually the latest, so continue using findLatestRecord
            capital_structure: findLatestRecord(allData.capital_structure, reportDate, 'bdrq'),
        };
        isProcessing.value = false;
    }, 0);
  };

  return {
    processedReport,
    isProcessing,
    processReportForDate,
  };
}
