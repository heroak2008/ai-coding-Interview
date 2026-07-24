$env:JAVA_HOME = "C:\Program Files\Eclipse Adoptium\jdk-21.0.11.10-hotspot"
$env:Path = "$env:Path;$env:JAVA_HOME\bin;D:\software\apache-maven-3.9.16\bin"
mvn spring-boot:run "-f" "D:\code\coding\secondhand-market\java\pom.xml"