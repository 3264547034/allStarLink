package com.allstarlink.dashboard.module.maptile.support;

import com.allstarlink.dashboard.module.maptile.model.dto.TileBuilderCommandDto;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Component;
import org.springframework.web.client.HttpStatusCodeException;
import org.springframework.web.client.RestTemplate;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Linux 切片接口调用器。
 */
@Component
public class TileBuilderCommandExecutor {

    @Value("${map-tile.trigger-service-upload-url:http://8.136.185.180:8090/upload-geojson}")
    private String triggerServiceUploadUrl;

    @Value("${map-tile.trigger-service-topology-upload-url:http://8.136.185.180:8090/upload-topology}")
    private String triggerServiceTopologyUploadUrl;

    @Value("${map-tile.trigger-service-url:http://8.136.185.180:8090/build-batch}")
    private String triggerServiceUrl;

    private final RestTemplate restTemplate = new RestTemplate();

    /**
     * 上传 GeoJSON 到 Linux 服务器。
     *
     * @param batchNo     小时级批次号
     * @param geoJsonPath 本机导出的 GeoJSON 路径
     */
    public void uploadGeoJson(String source, String batchNo, Path geoJsonPath) {
        try {
            // 1. 先读取本机导出的 GeoJSON 文件字节，避免二次转码改变内容。
            // 2. 再按 application/octet-stream 方式上传到 Linux，批次号通过查询参数传递。
            // 3. 如果 Linux 返回失败结果，则立即中断后续切片流程，避免远端拿到脏数据。
            byte[] content = Files.readAllBytes(geoJsonPath);

            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_OCTET_STREAM);

            ResponseEntity<Map> response = restTemplate.postForEntity(
                    triggerServiceUploadUrl + "?source=" + source + "&batchNo=" + batchNo,
                    new HttpEntity<byte[]>(content, headers),
                    Map.class
            );

            Map<?, ?> body = response.getBody();
            if (body == null) {
                throw new RuntimeException("Linux GeoJSON 上传接口返回为空");
            }

            Object success = body.get("success");
            if (!(success instanceof Boolean) || !((Boolean) success)) {
                throw new RuntimeException("Linux GeoJSON 上传失败: " + body.get("message"));
            }
        } catch (IOException exception) {
            throw new RuntimeException("读取 GeoJSON 文件失败", exception);
        } catch (HttpStatusCodeException exception) {
            throw new RuntimeException(buildHttpErrorMessage("调用 Linux GeoJSON 上传接口失败", exception), exception);
        } catch (Exception exception) {
            throw new RuntimeException("调用 Linux GeoJSON 上传接口失败", exception);
        }
    }

    /**
     * 上传拓扑缓存文件到 Linux 服务器。
     *
     * @param batchNo    小时级批次号
     * @param cacheType  缓存类型，支持 edges / adjacency
     * @param cachePath  本机缓存文件路径
     */
    public void uploadTopologyCache(String source, String batchNo, String cacheType, Path cachePath) {
        try {
            byte[] content = Files.readAllBytes(cachePath);

            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_OCTET_STREAM);

            ResponseEntity<Map> response = restTemplate.postForEntity(
                    triggerServiceTopologyUploadUrl + "?source=" + source + "&batchNo=" + batchNo + "&type=" + cacheType,
                    new HttpEntity<byte[]>(content, headers),
                    Map.class
            );

            Map<?, ?> body = response.getBody();
            if (body == null) {
                throw new RuntimeException("Linux 拓扑缓存上传接口返回为空");
            }

            Object success = body.get("success");
            if (!(success instanceof Boolean) || !((Boolean) success)) {
                throw new RuntimeException("Linux 拓扑缓存上传失败: " + body.get("message"));
            }
        } catch (IOException exception) {
            throw new RuntimeException("读取拓扑缓存文件失败", exception);
        } catch (HttpStatusCodeException exception) {
            throw new RuntimeException(buildHttpErrorMessage("调用 Linux 拓扑缓存上传接口失败", exception), exception);
        } catch (Exception exception) {
            throw new RuntimeException("调用 Linux 拓扑缓存上传接口失败", exception);
        }
    }

    /**
     * 调用 Linux 侧 Python 切片服务。
     *
     * @param commandDto 切片命令参数
     */
    public void buildBatch(TileBuilderCommandDto commandDto) {
        try {
            // 1. 先把 batchNo 和图层参数组装成 JSON 请求体，保持远端接口输入稳定。
            // 2. 再调用 Linux 上的 Python 服务，由 Linux 本机负责执行 docker exec。
            // 3. 如果 Linux 返回失败结果，则把远端返回信息原样抛出，方便直接定位问题。
            Map<String, Object> requestBody = new LinkedHashMap<String, Object>();
            requestBody.put("source", commandDto.getSource());
            requestBody.put("batchNo", commandDto.getBatchNo());
            requestBody.put("layerName", commandDto.getLayerName());
            requestBody.put("minZoom", commandDto.getMinZoom());
            requestBody.put("maxZoom", commandDto.getMaxZoom());

            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);

            @SuppressWarnings("unchecked")
            Map<String, Object> response = restTemplate.postForObject(
                    triggerServiceUrl,
                    new HttpEntity<Map<String, Object>>(requestBody, headers),
                    Map.class
            );

            if (response == null) {
                throw new RuntimeException("Linux 切片服务返回为空");
            }

            Object success = response.get("success");
            if (!(success instanceof Boolean) || !((Boolean) success)) {
                throw new RuntimeException("Linux 切片服务执行失败: " + response.get("message"));
            }
        } catch (HttpStatusCodeException exception) {
            throw new RuntimeException(buildHttpErrorMessage("调用 Linux 切片接口失败", exception), exception);
        } catch (Exception exception) {
            throw new RuntimeException("调用 Linux 切片接口失败", exception);
        }
    }

    /**
     * 拼接远端 HTTP 错误信息。
     *
     * @param prefix    统一异常前缀
     * @param exception HTTP 异常
     * @return 包含状态码和响应体的错误信息
     */
    private String buildHttpErrorMessage(String prefix, HttpStatusCodeException exception) {
        return prefix
                + "，status=" + exception.getRawStatusCode()
                + "，response=" + exception.getResponseBodyAsString();
    }
}
