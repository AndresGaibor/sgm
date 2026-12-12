<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/ScriptingFunctions/AutoNumber.htm -->
<!-- descargado: 2026-12-12 -->

# AutoNumber

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 AutoNumber | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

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
 
- Script regular statements 
 
 



 
 
 
 
1. 
 AutoNumber
 Last updated: 2026-12-11 
 
This statement creates a unique integer value for each distinct evaluated value in a field encountered during 
 the script execution. 

 
You can also use the autonumber Script function function inside a LOAD statement, but this has some limitations when you want to use an optimized load. You can create an optimized load by loading the data from a QVD file first, and then using the AutoNumber statement to convert values to symbol keys.

 
 Syntax:  

 
 AutoNumber   *fieldlist   [Using   namespace]   ] 

 
 Arguments:  

 
 Arguments 
 
 
 
 
 Argument 
 Description 
 
 
 
 
 *fieldlist 
 
 
A comma-separated list of the fields where the values should be replaced by a unique integer value. 

 
You can use wildcard characters ? and * in the field names to include all fields with matching names. You can also use * to include all fields. You need to quote field names when wildcards are used.

 
 
 
 namespace 
 
 
 Using   namespace is optional. You can use this option if you want to create a namespace, where identical values in different fields share the same key.

 
If you do not use this option, all fields will have a separate key index.

 
 
 
 
 
 Limitations:  

 
When you have several LOAD statements in the script, you need to place the AutoNumber statement after the final LOAD statement.

 Example - script with AutoNumber 
 
2. Script example 

 
In this example, the data is first loaded without the AutoNumber statement. The AutoNumber statement is then added to show the effect.

 
3. Data used in the example

 
Load the following data as an inline load in the data load editor to create the script example below. Leave the AutoNumber statement commented out for now.

 RegionSales:
LOAD *, 
Region &'|'& Year &'|'& Month as KeyToOtherTable
INLINE
[ Region, Year, Month, Sales
North, 2014, May, 245
North, 2014, May, 347
North, 2014, June, 127
South, 2014, June, 645
South, 2013, May, 367
South, 2013, May, 221
];
 
Budget:
LOAD Budget, 
Region &'|'& Year &'|'& Month as KeyToOtherTable
INLINE
[Region, Year, Month, Budget
North, 2014, May, 200
North, 2014, May, 350
North, 2014, June, 150
South, 2014, June, 500
South, 2013, May, 300
South, 2013, May, 200
];

//AutoNumber KeyToOtherTable;

 
 
For more information about using inline loads, see Using inline loads to load data .

 
3. Create visualizations

 
Create two table visualizations in a Qlik Sense sheet . Add KeyToOtherTable , Region , Year , Month , and Sales as dimensions to the first table. Add KeyToOtherTable , Region , Year , Month , and Budget as dimensions to the second table. 

 
3. Result

 
 RegionSales table 
 
 
 
 
 
 
 
 
 
 
 
 
 KeyToOtherTable 
 Region 
 Year 
 Month 
 Sales 
 
 
 
 
 North|2014|June 
 North 
 2014 
 June 
 127 
 
 
 North|2014|May 
 North 
 2014 
 May 
 245 
 
 
 North|2014|May 
 North 
 2014 
 May 
 347 
 
 
 South|2013|May 
 South 
 2013 
 May 
 221 
 
 
 South|2013|May 
 South 
 2013 
 May 
 367 
 
 
 South|2014|June 
 South 
 2014 
 June 
 645 
 
 
 
 
 

 
 Budget table 
 
 
 
 
 
 
 
 
 
 
 
 
 KeyToOtherTable 
 Region 
 Year 
 Month 
 Budget 
 
 
 
 
 North|2014|June 
 North 
 2014 
 June 
 150 
 
 
 North|2014|May 
 North 
 2014 
 May 
 200 
 
 
 North|2014|May 
 North 
 2014 
 May 
 350 
 
 
 South|2013|May 
 South 
 2013 
 May 
 200 
 
 
 South|2013|May 
 South 
 2013 
 May 
 300 
 
 
 South|2014|June 
 South 
 2014 
 June 
 500 
 
 
 
 
3. Explanation

 
 The example shows a composite field KeyToOtherTable that links the two tables. AutoNumber is not used. Note the length of the KeyToOtherTable values.

 
3. Add AutoNumber statement 

 
Uncomment the AutoNumber statement in the load script :

 AutoNumber KeyToOtherTable; 
 
3. Result

 
 RegionSales table 
 
 
 
 
 
 
 
 
 
 
 
 
 KeyToOtherTable 
 Region 
 Year 
 Month 
 Sales 
 
 
 
 
 1 
 North 
 2014 
 June 
 127 
 
 
 1 
 North 
 2014 
 May 
 245 
 
 
 2 
 North 
 2014 
 May 
 347 
 
 
 3 
 South 
 2013 
 May 
 221 
 
 
 4 
 South 
 2013 
 May 
 367 
 
 
 4 
 South 
 2014 
 June 
 645 
 
 
 
 
 

 
 Budget table 
 
 
 
 
 
 
 
 
 
 
 
 
 KeyToOtherTable 
 Region 
 Year 
 Month 
 Budget 
 
 
 
 
 1 
 North 
 2014 
 June 
 150 
 
 
 1 
 North 
 2014 
 May 
 200 
 
 
 2 
 North 
 2014 
 May 
 350 
 
 
 3 
 South 
 2013 
 May 
 200 
 
 
 4 
 South 
 2013 
 May 
 300 
 
 
 4 
 South 
 2014 
 June 
 500 
 
 
 
 
3. Explanation

 
 The KeyToOtherTable field values have been replaced with unique integer values and, as a result, the length of the field values has been reduced, thus conserving memory. The key fields in both tables are affected by AutoNumber and the tables remain linked. The example is brief for demonstration purposes, but would be meaningful with a table containing a large number of rows.

 
 
 
 
2. Field

 
A field contains values, loaded from a data source. At a basic level, a field corresponds to a column in a table. Fields are used to create dimensions and measures in visualizations.

 
 See : Fields 

 
 
2. Visualization

 
Visualizations are charts, extensions, and other objects that visualize your data for exploration in a sheet.

 
 Similar terms : Chart

 
 See : Working with visualizations 

 
 
2. Sheet

 
Sheets are components of Qlik Sense applications. They present visualizations to application users so they can explore, analyze, and discover data. Sheets can be public or private.

 
 Similar terms : Dashboard, worksheet

 
 See :  Sheet view 

 
 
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

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
