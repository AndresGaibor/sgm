<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/CounterAggregationFunctions/counter-aggregation-functions.htm -->
<!-- descargado: 2026-12-12 -->

# Counter aggregation functions

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 Counter aggregation functions | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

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
 Counter aggregation functions
 Last updated: 2026-12-11 
 
Counter aggregation functions return various types of counts of an expression over a number of records in a data load script or a number of values in a chart dimension .

 

 Use the drop-down on each function to see a brief description and the syntax of each function. Click the function name in the syntax description for further details. 
 

 
2. Counter aggregation functions in the data load script

 Count 
 
 Count() returns the number of values aggregated in expression, as defined by a group by clause.

 

 count ( [ distinct ] expression | * ) 
 

 
 MissingCount 
 
 MissingCount() returns the number of missing values aggregated in the expression, as defined by a group by clause.

 

 MissingCount ( [ 
 distinct ] expression ) 
 

 
 NullCount 
 
 NullCount() returns the number of NULL values aggregated in the expression, as defined by a group by clause.

 

 NullCount ( [ 
 distinct ] expression ) 
 

 
 NumericCount 
 

 NumericCount() returns the number of numeric values found in the expression, 
 as defined by a group by clause.

 

 NumericCount ( [ 
 distinct ] expression ) 
 

 
 TextCount 
 
 TextCount() returns the number of field values that are non-numeric aggregated in the expression, as defined by a group by clause.

 

 TextCount ( [ 
 distinct ] expression ) 
 

 
 
2. Counter aggregation functions in chart expressions

 
The following counter aggregation functions can be used in charts.

 Count 
 

 Count() 
 is used to aggregate the number of values, text and numeric, in each chart dimension. 

 
 count ( {[SetExpression] [ DISTINCT ] [ TOTAL [<fld {,fld}>]]} expr ) 
 

 
 MissingCount 
 

 MissingCount() 
 is used to aggregate the number of missing values in each chart dimension. Missing values are all non-numeric values.

 
 missingcount ( {[SetExpression] [ DISTINCT ] 
[ TOTAL [<fld {,fld}>]] expr ) 
 

 
 NullCount 
 

 NullCount() 
 is used to aggregate the number of null  values in each chart dimension. 

 
 nullcount ( {[SetExpression][ DISTINCT ] [ TOTAL [<fld {,fld}>]]} expr ) 
 

 
 NumericCount 
 

 NumericCount() 
 aggregates the number of numeric values in each chart dimension. 

 
 numericcount ( {[SetExpression] [ DISTINCT ] [ TOTAL [<fld {,fld}>]]} expr ) 
 

 
 TextCount 
 

 TextCount() 
 is used to aggregate the number of field values that are non-numeric in each chart dimension.

 
 textcount ( {[SetExpression] [ DISTINCT ] [ TOTAL [<fld {,fld}>]]} expr ) 
 

 
 
 
 
2. Load script

 
The load script is a sequence of statements that defines what data to load and how to link the different loaded tables. It can be generated with the Data manager , or with the Data load editor , where it also can be viewed and edited.

 
 Similar terms : Script

 
 See : Loading and transforming data with scripting 

 
 
2. Chart

 
Charts are objects where calculations, aggregations, and groupings can be made. Graphical visualizations, such as bar charts and pie charts are common examples, but also non-graphical objects such as pivot tables are charts. 

 
A chart consists of dimensions and measures, where the measures are calculated once per dimensional value. If the chart contains multiple dimensions, the measures are calculated once per combination of dimensional values.

 
 Similar terms : Visualization, Hypercube, Cube

 
 See : Choosing the right visualization 

 
 
2. Dimension

 
3. In Analytics Services :

 
A dimension is an entity used to categorize data in a chart. For example, the slices in a pie chart or the bars of a bar chart represent individual values in a dimension. Dimensions are often a single field with discrete values, but can also be calculated in an expression.

 
 Similar terms : Category, group

 
 See : Data grouping with dimensions 

 
3. In Data Integration :

 
A dimension is a dataset in a data mart that forms part of the star schema. Dimension datasets hold the descriptive information for all related fields that are included in the fact table’s records. A few common examples of dimension datasets are Customer and Product. Since the data in a dimension dataset is often denormalized, dimension datasets have a large number of columns. 

 
 See : Creating and managing data marts 

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
