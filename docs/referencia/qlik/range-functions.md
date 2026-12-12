<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/ChartFunctions/RangeFunctions/RangeFunctionsInCharts.htm -->
<!-- descargado: 2026-12-12 -->

# Range functions

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 Range functions | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

 Skip to main content 
 Skip to complementary content 

 

 
 
 Close 
 
 
 Loading SearchUnify's search 
 
 If you need assistance with your product, please contact Qlik Support. 
 Qlik Customer Portal 
 
 
 
 

 



 
 


 
 
 
 
 
 
 
 

 
 
 

 



 
 

 

 
 
 Leave your feedback here 
 
 
 
 
 
 
 

 
 
 
 
 

 

 
 Qlik Cloud 

 
- Analyzing data 
 
- Loading and modeling analytics data 
 
- Loading analytics data 
 
- Script syntax and chart functions 
 
- Script and chart functions 
 
 



 
 
 
 Expand/Collapse all 
1. 
 Range functions
 Last updated: 2026-12-11 
 
The range functions are functions that take an array of values and produce a single value as a result. All range functions can be used in both the data load script and in chart expressions.

 
For example, in a visualization , a range function can calculate a single value from an inter-record array. In the data load script, a range function can calculate a single value from an array of values in an internal table.

 

 Use the drop-down on each function to see a brief description and the syntax of each function. Click the function name in the syntax description for further details. 
 

 Information note Range functions replace the following general 
numeric functions: numsum , 
 numavg , numcount , 
 nummin and nummax , which should now be regarded as obsolete. 
 
2. Basic range functions

 RangeMax 
 
 RangeMax() returns the highest numeric values found within the expression or field. 

 
 rangemax ( first_expr[, Expression] ) 
 

 
 RangeMaxString 
 
 RangeMaxString() returns the last value in the text sort order that it finds in the expression or field. 

 
 rangemaxstring ( first_expr[, Expression] ) 
 

 
 RangeMin 
 
 RangeMin()  returns the lowest numeric values found within the expression or field. 

 
 rangemin ( first_expr[, Expression] ) 
 

 
 RangeMinString 
 

 RangeMinString() returns the first value in the text sort order that it finds in the expression or field. 

 
 rangeminstring ( first_expr[, Expression] ) 
 

 
 RangeMode 
 

 RangeMode() finds the most commonly occurring value (mode value) in the expression or field. 

 
 rangemode ( first_expr[, Expression] ) 
 

 
 RangeOnly 
 

 RangeOnly() is a dual function that returns a value if the expression evaluates to one unique value. If this is not the case then NULL  is returned. 

 
 rangeonly ( first_expr[, Expression] ) 
 

 
 RangeSum 
 

 RangeSum() returns the sum of a range of values. All non-numeric 
 values are treated as 0. 

 
 rangesum ( first_expr[, Expression] ) 
 

 
 
2. Counter range functions

 RangeCount 
 

 RangeCount()  returns the number of values, both text and numeric, in the expression or field. 

 
 rangecount ( first_expr[, Expression] ) 
 

 
 RangeMissingCount 
 

 RangeMissingCount() returns the number of non-numeric values (including NULL ) in the expression or field. 

 
 rangemissingcount ( first_expr[, Expression] ) 
 

 
 RangeNullCount 
 

 RangeNullCount() finds the number of NULL  values in the expression or field.

 
 rangenullcount ( first_expr[, Expression] ) 
 

 
 RangeNumericCount 
 

 RangeNumericCount() finds the number of numeric values in an expression or field. 

 
 rangenumericcount ( first_expr[, Expression] ) 
 

 
 RangeTextCount 
 

 RangeTextCount() returns the number of text values in an expression or field. 

 
 rangetextcount ( first_expr[, Expression] ) 
 

 
 
2. Statistical range functions

 RangeAvg 
 
 RangeAvg() returns the average of a range. Input to the function can be either a range of values or an expression.

 
 rangeavg ( first_expr[, Expression] ) 
 

 
 RangeCorrel 
 
 RangeCorrel() returns the correlation coefficient for two sets of data. The correlation coefficient is a measure of the relationship between the data sets. 

 
 rangecorrel ( x_values 
 , y_values[, Expression] ) 
 

 
 RangeFractile 
 
 RangeFractile() returns the value that corresponds to the n-th fractile (quantile) of a range of numbers. 

 
 rangefractile ( fractile, first_expr[ ,Expression] ) 
 

 
 RangeKurtosis 
 
 RangeKurtosis() returns the value that corresponds to the kurtosis of a range of numbers. 

 
 rangekurtosis ( first_expr[, Expression] ) 
 

 
 RangeSkew 
 
 RangeSkew() returns the value corresponding to the skewness of a range of numbers. 

 
 rangeskew ( first_expr[, Expression] ) 
 

 
 RangeStdev 
 
 RangeStdev() finds the standard deviation of a range of numbers.

 
 rangestdev ( expr1[, Expression] ) 
 

 
 
2. Financial range functions

 RangeIRR 
 

 RangeIRR() returns the internal rate of return for a 
 series of cash flows represented by the input values. 

 
 
 RangeIRR (value[, value][, Expression])

 
 RangeNPV 
 
 RangeNPV() returns the net present value of an investment 
 based on a discount rate and 
 a series of future periodic payments (negative values) and incomes (positive values). 
The result has a default number format of money . 

 
 RangeNPV (discount_rate, 
 value[, value][, Expression])

 
 RangeXIRR 
 

 RangeXIRR() returns the internal rate of return (yearly) for a 
 schedule of cash flows that is not necessarily periodic. To calculate 
 the internal rate of return for a series of periodic cash flows, use the 
 RangeIRR 
 function.

 
 
 RangeXIRR (values, 
 dates[, Expression])

 
 RangeXNPV 
 

 RangeXNPV() returns the net present value for a schedule of cash flows (not necessarily periodic) represented by paired numbers in the expressions given by pmt and date . All payments are discounted based on a 365-day year.

 
 
 RangeXNPV (discount_rate, 
 values, dates[, Expression])

 
 
2. Learn more
  
- Inter-record functions 
 
 
 
 
2. Load script

 
The load script is a sequence of statements that defines what data to load and how to link the different loaded tables. It can be generated with the Data manager , or with the Data load editor , where it also can be viewed and edited.

 
 Similar terms : Script

 
 See : Loading and transforming data with scripting 

 
 
2. Visualization

 
Visualizations are charts, extensions, and other objects that visualize your data for exploration in a sheet.

 
 Similar terms : Chart

 
 See : Working with visualizations 

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
