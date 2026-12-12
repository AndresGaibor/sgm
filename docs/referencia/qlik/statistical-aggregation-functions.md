<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/StatisticalAggregationFunctions/statistical-aggregation-functions.htm -->
<!-- descargado: 2026-12-12 -->

# Statistical aggregation functions

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 Statistical aggregation functions | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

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
 
- Aggregation functions 
 
 



 
 
 
 Expand/Collapse all 
1. 
 Statistical aggregation functions
 Last updated: 2026-12-11 
 

 

 

 Use the drop-down on each function to see a brief description and the syntax of each function. Click the function name in the syntax description for further details. 
 

 
2. Statistical aggregation functions in the data load script

 
The following statistical aggregation functions can be used in scripts. 

 Avg 
 
 Avg() finds the average value of the aggregated data in the expression over 
 a number of records as defined by a group by clause.

 

 avg ( [ distinct ] expression ) 
 

 
 Correl 
 
 Correl() returns
 the aggregated correlation coefficient for a series of coordinates represented 
 by paired numbers in x-expression and y-expression iterated over a number 
 of records as defined by a group by 
 clause. 

 

 correl ( x-expression, y-expression ) 
 

 
 Fractile 
 
 Fractile() 
 finds the value that corresponds to the inclusive fractile (quantile) of the aggregated data in the expression over 
 a number of records as defined by a group by clause.

 

 fractile ( expression, fractile ) 
 

 
 FractileExc 
 
 FractileExc() 
 finds the value that corresponds to the exclusive fractile (quantile) of the aggregated data in the expression over 
 a number of records as defined by a group by clause.

 

 fractileexc ( expression, fractile ) 
 

 
 Kurtosis 
 
 Kurtosis() returns
 the kurtosis of the data in the expression over 
 a number of records as defined by a group by clause. 

 

 kurtosis ( [ distinct ] expression 
 ) 
 

 
 LINEST_B 
 
 LINEST_B() returns
 the aggregated b value (y-intercept) of a linear regression defined by 
 the equation y=mx+b for a series of coordinates represented by paired 
 numbers in x-expression and y-expression iterated over a number 
 of records as defined by a group by 
 clause.

 

 linest_b ( y-expression, x-expression [, y0 [, x0 ]] ) 
 

 
 LINEST_df 
 
 LINEST_DF() returns 
 the aggregated degrees of freedom of a linear regression defined by the 
 equation y=mx+b for a series of coordinates represented by paired numbers 
 in x-expression and y-expression iterated over a number of records as defined by a 
 group by clause. 

 

 linest_df ( y-expression, x-expression [, y0 [, x0 ]] ) 
 

 
 LINEST_f 
 
This script function returns 
 the aggregated F statistic ( r 2 /(1-r 2 ) ) of a linear 
 regression defined by the equation y=mx+b for a series of coordinates 
 represented by paired numbers in x-expression and y-expression iterated 
 over a number of records as defined by a group 
 by clause.

 

 linest_f ( y-expression, x-expression [, y0 [, x0 ]] ) 
 

 
 LINEST_m 
 
 LINEST_M() returns
 the aggregated m value (slope) of a linear regression defined by the equation 
 y=mx+b for a series of coordinates represented by paired numbers in x-expression and y-expression 
 iterated over a number of records as defined by a group by clause. 

 

 linest_m ( y-expression, x-expression [, y0 [, x0 ]] ) 
 

 
 LINEST_r2 
 
 LINEST_R2() returns
 the aggregated r 2 
 value (coefficient of determination) of a linear regression defined by 
 the equation y=mx+b for a series of coordinates represented by paired 
 numbers in x-expression and y-expression iterated over a number 
 of records as defined by a group by clause. 

 

 linest_r2 ( y-expression, x-expression [, y0 [, x0 ]] ) 
 

 
 LINEST_seb 
 
 LINEST_SEB() returns 
 the aggregated standard error of the b value of a linear regression defined 
 by the equation y=mx+b for a series of coordinates represented by paired 
 numbers in x-expression and y-expression iterated over a number 
 of records as defined by a group by 
 clause. 

 

 linest_seb ( y-expression, x-expression [, y0 [, x0 ]] ) 
 

 
 LINEST_sem 
 
 LINEST_SEM() returns 
 the aggregated standard error of the m value of a linear regression defined 
 by the equation y=mx+b for a series of coordinates represented by paired 
 numbers in x-expression and y-expression iterated over a number 
 of records as defined by a group by 
 clause. 

 

 linest_sem ( y-expression, x-expression [, y0 [, x0 ]] ) 
 

 
 LINEST_sey 
 
 LINEST_SEY() returns 
 the aggregated standard error of the y estimate of a linear regression 
 defined by the equation y=mx+b for a series of coordinates represented 
 by paired numbers in x-expression and y-expression iterated over a number 
 of records as defined by a group by 
 clause. 

 

 linest_sey ( y-expression, x-expression [, y0 [, x0 ]] ) 
 

 
 LINEST_ssreg 
 
 LINEST_SSREG() returns the 
 aggregated regression sum of squares of a linear regression defined by 
 the equation y=mx+b for a series of coordinates represented by paired 
 numbers in x-expression and y-expression iterated over a number 
 of records as defined by a group by 
 clause.

 

 linest_ssreg ( y-expression, x-expression [, y0 [, x0 ]] ) 
 

 
 Linest_ssresid 
 
 LINEST_SSRESID() returns 
 the aggregated residual sum of squares of a linear regression defined 
 by the equation y=mx+b for a series of coordinates represented by paired 
 numbers in x-expression and y-expression iterated over a number 
 of records as defined by a group by 
 clause.

 

 linest_ssresid ( y-expression, x-expression [, y0 [, x0 ]] ) 
 

 
 Median 
 
 Median() returns
 the aggregated median of the values in the expression over a number of records as defined by a 
 group by clause.

 

 median ( expression ) 
 

 
 Skew 
 
 Skew() returns 
 the skewness of expression over 
 a number of records as defined by a group by clause.

 

 skew ( [ distinct ] expression ) 
 

 
 Stdev 
 
 Stdev() returns
 the standard deviation of the values given by the expression 
 over a number of records as defined by a group by clause.

 

 stdev ( [ distinct ] expression ) 
 

 
 Sterr 
 
 Sterr() returns
 the aggregated standard error ( stdev/sqrt(n) ) for a series of values represented 
 by the expression iterated over a 
 number of records as defined by a group by clause. 

 

 sterr ( [ distinct ] expression ) 
 

 
 STEYX 
 
 STEYX() returns 
 the aggregated standard error of the predicted y-value for each x-value 
 in the regression for a series of coordinates represented by paired numbers 
 in x-expression and y-expression 
 iterated over a number of records as defined by a group by clause.

 

 steyx ( y-expression, x-expression) 
 

 
 
2. Statistical aggregation functions in chart expressions

 
The following statistical aggregation functions can be used in charts :

 Avg 
 
 Avg() returns the aggregated average of the expression or field iterated over the chart dimensions. 

 
 avg ( {[SetExpression] [ DISTINCT ] [ TOTAL [<fld{, fld}>]]} expr ) 
 

 
 Correl 
 
 Correl() returns the aggregated correlation coefficient for two data sets. The correlation function is a measure of the relationship between the data sets and is aggregated for (x,y) value pairs iterated over the chart dimensions. 
 
 correl ( {[SetExpression] [ TOTAL [<fld {, fld}>]]} value1, value2  ) 
 
 Fractile 
 
 Fractile() finds the value that corresponds to the inclusive fractile (quantile) of the aggregated data in the range given by the expression 
 iterated over the chart dimensions. 

 
 fractile ( {[SetExpression] [ TOTAL [<fld {, fld}>]]} expr, fraction ) 
 

 
 FractileExc 
 
 FractileExc() finds the value that corresponds to the exclusive fractile (quantile) of the aggregated data in the range given by the expression 
 iterated over the chart dimensions. 

 
 fractileexc ( {[SetExpression] [ TOTAL [<fld {, fld}>]]} expr, fraction ) 
 

 
 Kurtosis 
 
 Kurtosis() finds the kurtosis of the range of data aggregated in the expression or field iterated over the chart dimensions. 

 
 kurtosis ( {[SetExpression] [ DISTINCT ] [ TOTAL [<fld{, fld}>]]} expr ) 
 

 
 LINEST_b 
 
 LINEST_B() returns the 
 aggregated b value (y-intercept) of a linear regression defined by the equation y=mx+b for a series of coordinates represented by paired numbers in the expressions given by the expressions x_value and y_value , iterated over the chart dimensions. 

 
 linest_r2 ({[SetExpression] [ TOTAL [<fld{ ,fld}>]] }y_value, x_value[, y0_const[, x0_const]] ) 
 

 
 LINEST_df 
 
 LINEST_DF() returns the 
 aggregated degrees of freedom of a linear regression defined by the equation 
 y=mx+b for a series of coordinates represented by paired numbers in the expressions given by x_value and 
 y_value , iterated over the chart dimensions. 

 
 linest_df ( {[SetExpression] [TOTAL [<fld{, fld}>]]} y_value, x_value [, y0_const [, x0_const]] ) 
 

 
 LINEST_f 
 
 LINEST_F() returns the 
 aggregated F statistic (r2/(1-r2)) of a linear regression defined by the 
 equation y=mx+b for a series of coordinates represented by paired numbers in the expressions given by x_value and 
the y_value , iterated over the chart dimensions. 

 
 linest_f ( {[SetExpression] [ TOTAL [<fld{, fld}>]]} y_value, x_value [, y0_const [, x0_const]] ) 
 

 
 LINEST_m 
 
 LINEST_M() returns the 
 aggregated m value (slope) of a linear regression defined by the equation 
 y=mx+b for a series of coordinates represented by paired numbers given by the expressions x_value and y_value , iterated over the chart dimensions. 

 
 linest_m ( {[SetExpression] [ TOTAL [<fld{, fld}>]]} y_value, x_value [, y0_const [, x0_const]] ) 
 

 
 LINEST_r2 
 
 LINEST_R2() returns the 
 aggregated r2 value (coefficient of determination) of a linear regression 
 defined by the equation y=mx+b for a series of coordinates represented by paired numbers given by the expressions x_value and y_value , iterated over the chart dimensions. 

 
 linest_r2 ({[SetExpression] [ TOTAL [<fld{ ,fld}>]] }y_value, x_value[, y0_const[, x0_const]] ) 
 

 
 LINEST_seb 
 
 LINEST_SEB() returns the 
 aggregated standard error of the b value of a linear regression defined 
 by the equation y=mx+b for a series of coordinates represented by paired numbers given by the expressions x_value and y_value , iterated over the chart 
dimensions. 

 
 linest_seb ( {[SetExpression] [ TOTAL [<fld{ ,fld}>]] }y_value, x_value[, y0_const[, x0_const]] ) 
 

 
 LINEST_sem 
 
 LINEST_SEM() returns the 
 aggregated standard error of the m value of a linear regression defined 
 by the equation y=mx+b for a series of coordinates represented by paired numbers given by the expressions x_value and y_value , iterated over the chart 
dimensions. 

 
 linest_sem ( [{set_expression}][ distinct ] [ total [<fld {,fld}>] ] y-expression, 
 x-expression [, y0 [, x0 ]]  ) 

 
 LINEST_sey 
 
 LINEST_SEY() returns the 
 aggregated standard error of the y estimate of a linear regression defined 
by the equation y=mx+b for a series of coordinates represented by paired 
 numbers given by the expressions x_value and y_value , iterated over the chart 
dimensions. 

 
 linest_sey ( {[SetExpression] [ TOTAL [<fld{ ,fld}>]] }y_value, x_value[, y0_const[, x0_const]] ) 
 

 
 LINEST_ssreg 
 
 LINEST_SSREG() returns the 
 aggregated regression sum of squares of a linear regression defined by the equation y=mx+b for a series of coordinates represented by paired 
 numbers given by the expressions x_value and y_value , iterated over the chart 
 dimensions. 

 
 linest_ssreg ( {[SetExpression] [ TOTAL [<fld{ ,fld}>]] }y_value, x_value[, y0_const[, x0_const]] ) 
 

 
 LINEST_ssresid 
 
 LINEST_SSRESID() returns the 
 aggregated residual sum of squares of a linear regression defined by the 
equation y=mx+b for a series of coordinates represented by paired numbers in the expressions given by x_value and y_value , iterated over the chart dimensions. 

 
 linest_ssresid ( {[SetExpression] [ TOTAL [<fld{ ,fld}>]] }y_value, x_value[, y0_const[, x0_const]] ) 
 

 
 Median 
 
 Median() returns the median value of the range of values aggregated in the expression iterated over the chart dimensions. 
 
 median ( {[SetExpression] [ TOTAL [<fld{, fld}>]]} expr ) 
 
 MutualInfo 
 

 MutualInfo calculates the mutual information (MI) between two fields or between aggregated values in Aggr() . 

 

 
 MutualInfo {[SetExpression] [ DISTINCT ] [ TOTAL target, driver [, datatype [, breakdownbyvalue [, samplesize ]]] ) 
 

 
 
 
 Skew 
 
 Skew() returns the aggregated skewness 
of the expression or field iterated over the chart dimensions. 

 
 skew {[SetExpression] [ DISTINCT ] [ TOTAL [<fld{ ,fld}>]]} expr ) 
 

 
 Stdev 
 
 Stdev() finds the standard deviation of the range of data aggregated in the expression or field iterated over the chart dimensions. 

 
 stdev ( {[SetExpression] [ DISTINCT ] [ TOTAL [<fld{, fld}>]]} expr ) 
 

 
 Sterr 
 
 Sterr() finds the value of the standard error of the mean, (stdev/sqrt(n)) , for the series of values aggregated in the expression iterated over the chart dimensions. 

 
 sterr ( {[SetExpression] [ DISTINCT ] [ TOTAL [<fld{, fld}>]]} expr ) 
 

 
 STEYX 
 
 STEYX() returns the 
 aggregated standard error when predicting y -values for each x -value in a linear regression given by a series of coordinates represented by paired numbers in the expressions given by y_value and x_value . 

 
 steyx {[SetExpression] [ TOTAL [<fld{, fld}>]]} y_value, x_value ) 
 

 
 
 
 
2. Aggregation

 
An aggregation is a calculation using multiple records in the source tables. Often it is a single field aggregated with a function such as sum, count, min, max, or average. For example, the sum of sales.

 
 Similar terms : Calculation, Measure, Metric

 
 See : Measures 

 
 
2. Chart

 
Charts are objects where calculations, aggregations, and groupings can be made. Graphical visualizations, such as bar charts and pie charts are common examples, but also non-graphical objects such as pivot tables are charts. 

 
A chart consists of dimensions and measures, where the measures are calculated once per dimensional value. If the chart contains multiple dimensions, the measures are calculated once per combination of dimensional values.

 
 Similar terms : Visualization, Hypercube, Cube

 
 See : Choosing the right visualization 

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
