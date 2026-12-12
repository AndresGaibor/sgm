<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/ScriptPrefixes/Generic.htm -->
<!-- descargado: 2026-12-12 -->

# Generic

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 Generic | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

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
 
- Script statements and keywords 
 
- Script prefixes 
 
 



 
 
 
 Expand/Collapse all 
1. 
 Generic
 Last updated: 2026-12-11 
 

 The Generic load prefix allows for conversion of entity–attribute–value modeled data (EAV) into a traditional, normalized relational table structure. EAV modeling is alternatively referred to as "generic data modeling" or "open schema".

 
 
 
Example of EAV modeled data and an equivalent denormalized relational table

 
 
 
 
Example of EAV modeled data and an equivalent set of normalized relational tables

 
 
 
While it is technically possible to load and analyze EAV modeled data in Qlik , it is often easier to work with an equivalent traditional relational data structure. 

 
 Syntax:  

 
 Generic ( loadstatement | selectstatement 
 ) 
 

 
 
- For more information about using LOAD statements, see 
 Load .
 
- For more information about using SELECT statements, see Select .
 
 
 These topics may help you work with this function:

 
 Related topics 
 
 
 
 
 Topic 
 Description 
 
 
 
 
 Crosstable 
 The Crosstable load prefix transforms data that is horizontally-oriented into vertically-oriented data. From a purely functional perspective, it performs the opposite transformation to the Generic load prefix, although the prefixes typically serve entirely different use cases. 
 
 
 Generic databases 
 
 EAV structured data models are further described here. 
 
 
 
 
 
2. Example 1 – Transforming EAV structured data with the Generic load prefix

 Load script and chart expression 
 
Overview

 
Open the Data load editor and add the load script below to a new tab.

 
The load script contains a dataset which is loaded into a table named Transactions . The dataset includes a date field . The default MonthNames definition is used.

 
Load script

 
 Products:
Generic
Load * inline [
Product ID, Attribute, Value
13, Status, Discontinued
13, Color, Brown
20, Color, White
13, Size, 13-15
20, Size, 16-18
2, Status, Discontinued
5, Color, Brown
2, Color, White
44, Color, Brown
45, Size, 16-18
45, Color, Brown
]; 
 Results

 
Load the data and open a sheet. Create a new table and add this field as a dimension: Color .

 
Add this measure :

 
 =Count([Product ID]) 
 

 
Now you can inspect the number of products by color.

 
 Results table 
 
 
 
 
 Color 
 =Count([Product ID]) 
 
 
 
 
 Brown 
 4 
 
 
 White 
 2 
 
 
 
 
Note the shape of the data model, where each attribute has been broken out into a separate table named according to the original target table tag Product .Each table has the attribute as a suffix. One example of this is Product.Color . The resulting Product Attribute output records are associated by the Product ID .

 
 
Data model viewer representation of the results

 
 
 
 Resulting table of records: Products.Status 
 
 
 
 
 Product ID 
 Status 
 
 
 
 
 13 
 Discontinued 
 
 
 2 
 Discontinued 
 
 
 
 
 Resulting table of records: Products.Size 
 
 
 
 
 Product ID 
 Size 
 
 
 
 
 13 
 13-15 
 
 
 20 
 16-18 
 
 
 45 
 16-18 
 
 
 
 
 Resulting table of records: Products.Color 
 
 
 
 
 Product ID 
 Color 
 
 
 
 
 13 
 Brown 
 
 
 5 
 Brown 
 
 
 44 
 Brown 
 
 
 45 
 Brown 
 
 
 20 
 White 
 
 
 2 
 White 
 
 
 
 
 
 
 
2. Example 2 – Analyzing EAV structured data without the Generic load prefix

 Load script and chart expression 
 
Overview

 
This example shows how to analyze EAV structured data in its original form.

 
Open the Data load editor and add the load script below to a new tab.

 
The load script contains a dataset which is loaded into a table named Products in an EAV structure.

 
In this example, we are still counting products by color attribute. In order to analyze data structured in this way, you will need to apply expression-level filtering of products carrying the Attribute value Color .

 
Furthermore, individual attributes are not available to select as dimensions or fields, making it harder to determine how to build effective visualizations .

 
Load script

 
 Products:
Load * Inline
[
Product ID, Attribute, Value
13, Status, Discontinued
13, Color, Brown
20, Color, White
13, Size, 13-15
20, Size, 16-18
2, Status, Discontinued
5, Color, Brown
2, Color, White
44, Color, Brown
45, Size, 16-18
45, Color, Brown
]; 
 Results

 
Load the data and open a sheet. Create a new table and add this field as a dimension: Value .

 
Create the following measure:

 
 =Count({<Attribute={'Color'}>} [Product ID]) 
 

 

 Now you can inspect the number of products by color.

 
 Resulting table of records: Products.Status 
 
 
 
 
 Value 
 =Count({<Attribute={'Color'}>} [Product ID]) 
 
 
 
 
 Brown 
 4 
 
 
 White 
 2 
 
 
 
 
 
 
 
2. Example 3 – Denormalizing the resulting output tables from a Generic load (advanced)

 Load script and chart expression 
 
Overview

 
In this example, we show how the normalised data structure produced by the Generic load prefix can be denormalised back into a consolidated Product dimension table. This is an advanced modeling technique which can be employed as part of data model performance tuning.

 
Open the Data load editor and add the load script below to a new tab.

 
Load script

 
 Products:

Generic
Load * inline [
Product ID, Attribute, Value
13, Status, Discontinued
13, Color, Brown
20, Color, White
13, Size, 13-15
20, Size, 16-18
2, Status, Discontinued
5, Color, Brown
2, Color, White
44, Color, Brown
45, Size, 16-18
45, Color, Brown
];

RENAME TABLE Products.Color TO Products;

OUTER JOIN (Products)
LOAD * RESIDENT Products.Size;
 
OUTER JOIN (Products)
LOAD * RESIDENT Products.Status;
DROP TABLES Products.Size,Products.Status; 
 Results

 
Open the Data model viewer and note the shape of the resulting data model. Only one denormalized table is present. It is a combination of the three intermediary output tables: Products.Size , Products.Status , and Products.Color .

 
 Resulting internal data model 
 
 
 
 
 
Products

 
 
 
 
 
 
 
Product ID

 
 
 
 
 
Status

 
 
 
 
 
Color

 
 
 
 
 
Size

 
 
 
 
 
 Resulting table of records: Products 
 
 
 
 
 
 
 Product ID 
 Status 
 Color 
 Size 
 
 
 
 
 13 
 Discontinued 
 Brown 
 13-15 
 
 
 20 
 - 
 White 
 16-18 
 
 
 2 
 Discontinued 
 White 
 - 
 
 
 5 
 - 
 Brown 
 - 
 
 
 44 
 - 
 Brown 
 - 
 
 
 45 
 - 
 Brown 
 16-18 
 
 
 
 
Load the data and open a sheet. Create a new table and add this field as a dimension: Color .

 
Add this measure:

 
 =Count([Product ID]) 
 

 
 Results table 
 
 
 
 
 Color 
 =Count([Product ID]) 
 
 
 
 
 Brown 
 4 
 
 
 White 
 2 
 
 
 
 
 
 
2. Learn more
  
- 
 Load 
- Select 
- Crosstable 
- Generic databases 
 
 
 
 
 
 
 
2. Data load editor 
 

 
The Data load editor is a script editor that allows you to build and customize the script that loads data into your application.

 
 Similar terms : Script editor

 
 See : Loading and transforming data with scripting 

 
 
2. Load script

 
The load script is a sequence of statements that defines what data to load and how to link the different loaded tables. It can be generated with the Data manager , or with the Data load editor , where it also can be viewed and edited.

 
 Similar terms : Script

 
 See : Loading and transforming data with scripting 

 
 
2. Dataset

 
The term dataset is sometimes synonymous with table. It can refer to the original source table, the table after undergoing transformations, or the fact and dimension tables in a data mart.

 
It can also refer to a logical table, where there are several instance tables and views:

 
 
- 
 
Current data

 
 
- 
 
History, which holds previous versions of the table

 
 
- 
 
Changes

 
 
 
 See: Managing datasets 

 
 
2. Field

 
A field contains values, loaded from a data source. At a basic level, a field corresponds to a column in a table. Fields are used to create dimensions and measures in visualizations.

 
 See : Fields 

 
 
2. Measure

 
A measure is a calculation base on one ore more aggregations. For example, the sum of sales is a single aggregation, while the sum of sales divided by the count of customers is a measure based on two aggregations. 

 
 Similar terms : Aggregation, calculation, metric

 
 See : Measures 

 
 
2. Dimension

 
3. In Analytics Services :

 
A dimension is an entity used to categorize data in a chart. For example, the slices in a pie chart or the bars of a bar chart represent individual values in a dimension. Dimensions are often a single field with discrete values, but can also be calculated in an expression.

 
 Similar terms : Category, group

 
 See : Data grouping with dimensions 

 
3. In Data Integration :

 
A dimension is a dataset in a data mart that forms part of the star schema. Dimension datasets hold the descriptive information for all related fields that are included in the fact table’s records. A few common examples of dimension datasets are Customer and Product. Since the data in a dimension dataset is often denormalized, dimension datasets have a large number of columns. 

 
 See : Creating and managing data marts 

 
 
2. Visualization

 
Visualizations are charts, extensions, and other objects that visualize your data for exploration in a sheet.

 
 Similar terms : Chart

 
 See : Working with visualizations 

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
