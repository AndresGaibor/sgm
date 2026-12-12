<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/AggregationFunctions/aggregation-functions.htm -->
<!-- descargado: 2026-12-12 -->

# Aggregation functions

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 Aggregation functions | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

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
 
 



 
 
 
 
1. 
 Aggregation functions
 Last updated: 2026-12-11 
 
The family of functions known as aggregation functions consists of functions that take multiple field values as their input and return a single result per group, where the grouping is defined by a chart dimension or a group by clause in the script statement. 

 
Aggregation functions include Sum() , Count() , Min() , Max() , and many more. 

 
Most aggregation functions can be used in both the data load script and chart expressions, but the syntax differs.

 
 Limitations:  

 
The parameter of the aggregation function must not contain other aggregation functions, unless these inner aggregations contain the TOTAL qualifier. For 
more advanced nested aggregations, use the advanced function Aggr , in combination with a specified dimension. 

 
 
When naming an entity, avoid assigning the same name to more than one field, variable, or measure. There is a strict order of precedence for resolving conflicts between entities with identical names. This order is reflected in any objects or contexts in which these entities are used. This order of precedence is as follows:

 
 
- 
 
Inside an aggregation, a field has precedence over a variable. Measure labels are not relevant in aggregations and are not prioritized.

 
 
- 
 
Outside an aggregation, a measure label has precedence over a variable, which in turn has precedence over a field name.

 
 
- 
 
Additionally, outside an aggregation, a measure can be re-used by referencing its label, unless the label is in fact a calculated one. In that situation, the measure drops in significance in order to reduce risk of self-reference, and in this case the name will always be interpreted first as a measure label, second as a field name, and third as a variable name.

 
 
 
 
2. Using aggregation functions in a data load script

 
Aggregation functions can only be used inside LOAD and SELECT  statements.

 
2. Using aggregation functions in chart expressions

 
The parameter of the aggregation function must not contain other aggregation functions, unless these inner aggregations contain the TOTAL qualifier. For 
more advanced nested aggregations, use the advanced function Aggr , in combination with a specified dimension. 

 
An aggregation function aggregates over the set of possible records defined by the selection. However, an alternative set of records 
can be defined by using a set expression in set analysis .

 
See: Set analysis 

 
2. How aggregations are calculated

 
An aggregation loops over the records of a specific table, aggregating the records in it. For example, Count (< Field >) will count the number of records in the table where < Field > resides. Should you want to aggregate just the distinct field values, you need to use the distinct clause, such as Count ( distinct < Field >).

 
If the aggregation function contains fields from different tables, the aggregation function will loop over the records of the cross product of the tables of the constituent fields. This has a performance penalty, and for this reason such aggregations should be avoided, particularly when you have large amounts of data.

 
2. Aggregation of key fields

 
The way aggregations are calculated means that you cannot aggregate key fields because it is not clear which table should be used for the aggregation. For example, if the field < Key > links two tables, it is not clear whether Count (< Key >) should return the number of records from the first or the second table.

 
However, if you use the distinct clause, the aggregation is well-defined and can be calculated for a key field linked across two tables.

 
If you use a key field inside an aggregation function without the distinct clause, Qlik Sense will return a number which may be meaningless. The solution is to either use the distinct clause, or use a copy of the key – a copy that resides in one table only.

 
For example, in the following tables, ProductId is the key between the tables.

 
 
 ProductId key between Products and Details tables

 
 
 

 Count(ProductId) can be counted either in the Products table (which has only one record per product – ProductId is the primary key) or it can be counted in the Details table (which most likely has several records per product). If you want to count the number of distinct products, you should use Count(distinct ProductId) . If you want to count the number of rows in a specific table, you should not use the key.

 
3. Aggregations of key fields contained in three or more tables

 
The distinct prefix only works with key fields linking up to two tables. When grouping an aggregation over a key field that exists in three or more tables, any operation that requires frequency information for a field will return NULL . In the case of a key field linking three or more tables, a non-key copy of the field must be used instead.

 Related learning: 
 
 
- Associating Tables and Transforming Data 
 
 
 
 
 
 
2. Field

 
A field contains values, loaded from a data source. At a basic level, a field corresponds to a column in a table. Fields are used to create dimensions and measures in visualizations.

 
 See : Fields 

 
 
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

 
 
2. Load script

 
The load script is a sequence of statements that defines what data to load and how to link the different loaded tables. It can be generated with the Data manager , or with the Data load editor , where it also can be viewed and edited.

 
 Similar terms : Script

 
 See : Loading and transforming data with scripting 

 
 
2. Set analysis

 
Set analysis defines an alternative set of selections in a visualization different from those in the current selection. This allows for comparative analysis.

 
 See :  Set analysis 

 
2. Learn more
 
- Associating Tables and Transforming Data 
 
 
 
 
 
 
 
 
 


 
 
 
2.
