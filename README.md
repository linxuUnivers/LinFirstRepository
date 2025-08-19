# python3x



## 必要文件

必须包含：

/app 源码文件夹
/app/app.py 作为项目的启动入口
VERSION 版本信息


##  依赖包定义

请在 /app/requirements.txt 逐行记录项目依赖的公开的第三方库，流水线编译阶段将通过 pip install进行安装。

示例：

```
Flask==3.0.3
healthcheck
```

平台基础镜像已默认安装：
* boto3 
* pycryptodome
* requests
* gunicorn

## 日志打印

日志时间戳精确到3位毫秒

```
logging.basicConfig(
  format='%(asctime)s.%(msecs)03d %(levelname)s %(message)s', 
  datefmt='%Y-%m-%d %H:%M:%S',
  level=logging.INFO)
```


## 添加你的代码


所有代码请放置在 /app 文件夹


## 环境变量说明


### Service

| 环境变量名 | 描述 | 示例 |状态 |
| :--- | :--- | :--- |:--- |
| THUNDER_SERVICE_NAME | 服务名 | it-thunder-ops |可用|
| THUNDER_SERVICE_VERSION| 容器运行的镜像版本 | 1.0.0.12345678.00 |可用|
| THUNDER_SERVICE_CONTEXT_PATH| HTTP服务的根路径 | /apps/it/thunder/ops |可用|
| THUNDER_SERVICE_APP_ID| 所属应用ID | ABCD**********EFG |可用|
| THUNDER_SERVICE_UANP| 用户侧网络策略 | a/b/c/d |可用|
| THUNDER_SERVICE_START_OPTS| 服务启动参数 | -Dxx=123 |可用|
| THUNDER_SERVICE_CONFIG_DATA| 配置信息 | key1=value1;key2=value2...  |可用|
| CUSTOM_START_OPTS| 服务启动参数 | -Dxx=123 |计划弃用|
| PLATFORM_APP_ID| 所属应用ID | ABCD**********EFG |计划弃用|

### Cluster

| 环境变量名 | 描述 | 示例 |状态 |
| :--- | :--- | :--- |:--- |
| THUNDER_CLUSTER_NAME| 集群名 | esc-dev |可用|
| THUNDER_CLUSTER_ENV| 集群环境类型 | dev/qa/uat/prod | 可用|
| THUNDER_CLUSTER_DATA_CENTER| 集群所在数据中心 | beijing/tokyo | 可用|
| THUNDER_NACOS_SERVER| NACOS服务地址| http://hostname/nacos/ | 可用| 
| THUNDER_NACOS_NAMESPACE| nacos默认命名空间 | dev/qa/uat/prod | 可用|

### Cloud

| 环境变量名 | 描述 | 示例 |状态 |
| :--- | :--- | :--- |:--- |
| CLOUD_AWS_STACK_NAME| AWS Cloudformation资源堆栈名 | it-test-demo-ecsdev-sub-resource |可用|
| CLOUD_AWS_REGION_STATIC|AWS Region | ap-northeast-1 |可用|

### Spring

| 环境变量名 | 描述 | 示例 |状态 |
| :--- | :--- | :--- |:--- |
| SPRING_PROFILES_ACTIVE|Spring profile标签 | dev/qa/uat/prod |可用|
| SPRING_APPLICATION_NAME|Spring 应用名| it-thunder-ops |可用|
| SERVER_CONTEXT_PATH|Spring URL前缀 | /apps/it/test/demo |可用|
| APOLLO_META|阿波罗配置服务地址 | http://hostname/apollo/ |计划弃用|
| SPRING_CLOUD_CONFIG_URI|Spring 配置服务地址 | http://hostname/cfg/ |计划弃用|
| EUREKA_SERVER_URLS|Eureka服务地址 | http://hostname/hub-1/ |计划弃用|

