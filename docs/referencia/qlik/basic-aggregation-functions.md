<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/AggregationFunctions/basic-aggregation-functions.htm -->
<!-- descargado: 2026-12-12 -->

# Basic aggregation functions

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 Basic aggregation functions | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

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
 Basic aggregation functions
 Last updated: 2026-12-11 
 
Basic aggregation functions are a group of the most common aggregation functions.

 

 Use the drop-down on each function to see a brief description and the syntax of each function. Click the function name in the syntax description for further details. 
 

 
2. Basic aggregation functions in the data load script

 FirstSortedValue 
 
 FirstSortedValue() returns the value from the expression specified in value that corresponds to the result of sorting the sort_weight argument, for example, the name of the product with the lowest unit price. The nth value in the sort order, can be specified in rank . If more than one resulting value shares the same sort_weight for the specified rank , the function returns NULL . The sorted values are iterated over 
 a number of records, as defined by a group by clause, or aggregated across the full data set if no group by clause is defined.

 

 firstsorted ( [ 
 distinct ] expression, sort_weight 
 [, rank ] ) 
 

 
 Max 
 
 Max() finds the highest numeric value of the aggregated data in the expression, as defined by a group 
 by clause. By specifying a rank n , the nth highest value can be found.

 

 max ( expression[, rank] ) 
 
 

 
 Min 
 
 Min() returns the lowest numeric value of the aggregated data in the expression, as defined by a group 
 by clause. By specifying a rank n , the nth lowest value can be found.

 

 min ( expression[, rank] ) 
 
 

 
 Mode 
 
 Mode() returns the most commonly-occurring value, the mode value, of the aggregated data in the expression, as defined by a group by clause. The
 Mode() function can return numeric values 
 as well as text values. 

 

 mode ( expression 
 ) 
 
 

 
 Only 
 
 Only() returns a value if there is one and only one possible result from the aggregated data. If records contain only one value then that value is returned, otherwise NULL  is returned. Use the group by clause to evaluate over multiple records. The Only() function can return numeric and text values.

 

 only ( expression 
 ) 
 
 

 
 Sum Sum() calculates the total of the values aggregated in the expression, as defined by a group 
 by clause.
 sum ( [ distinct ]expression ) 
 
 
2. Basic aggregation functions in chart expressions

 
Chart aggregation functions can only be used on fields in chart expressions. The argument expression of one aggregation function must not contain another aggregation function. 

 FirstSortedValue 
 
 FirstSortedValue() returns the value from the expression specified in value that corresponds to the result of sorting the sort_weight argument, for example, the name of the product with the lowest unit price. The nth value in the sort order, can be specified in rank . If more than one resulting value shares the same sort_weight for the specified rank , the function returns NULL . 

 
 firstsortedvalue ([{SetExpression}] [DISTINCT] [TOTAL [<fld {,fld}>]] value, sort_weight [,rank])

 
 Max 
 

 Max() finds the highest value of the aggregated data. By specifying a rank n , the nth highest value can be found.
 
 max ( [{SetExpression}] [DISTINCT] [TOTAL [<fld {,fld}>]] expr [,rank] ) 
 
 Min 
 

 Min() 
 finds the lowest value of the aggregated data. By specifying a rank n , the nth lowest value can be found. 

 
 min ( [{SetExpression}] [DISTINCT] [TOTAL [<fld {,fld}>]] expr [,rank] ) 
 

 
 Mode 
 

 Mode() 
 finds the most commonly occurring value, the mode value, in the aggregated data. The Mode() function 
can process text values as well as numeric values.

 
 mode 
 ( {[SetExpression] [ TOTAL [<fld {,fld}>]]} expr ) 
 

 
 Only 
 

 Only() 
 returns a value if there is one and only one possible result from the aggregated data. For example, searching for the only product where the unit price =9 will return NULL if more than one product has a unit price of 9. 

 
 only ( [{SetExpression}] [DISTINCT] [TOTAL [<fld {,fld}>]] expr ) 
 

 
 Sum 
 

 Sum() 
 calculates the total of the values given by the expression or field across the aggregated data. 

 
 sum ( [{SetExpression}] [DISTINCT] [TOTAL [<fld {,fld}>]] expr] ) 
 

 
 
 
 
 
 
 
 
 
 
 
 


 
 
 
2.
