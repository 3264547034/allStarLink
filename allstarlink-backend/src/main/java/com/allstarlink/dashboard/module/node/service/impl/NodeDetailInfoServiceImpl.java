package com.allstarlink.dashboard.module.node.service.impl;

import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.node.mapper.AllStarLinkNodeMapper;
import com.allstarlink.dashboard.module.node.mapper.ArednNodeMapper;
import com.allstarlink.dashboard.module.node.mapper.BrandMeisterNodeMapper;
import com.allstarlink.dashboard.module.node.model.entity.AllStarLinkNodeDO;
import com.allstarlink.dashboard.module.node.model.entity.ArednNodeDO;
import com.allstarlink.dashboard.module.node.model.entity.BrandMeisterNodeDO;
import com.allstarlink.dashboard.module.node.model.response.ArednNodeDetailInfoResponse;
import com.allstarlink.dashboard.module.node.model.response.AslNodeDetailInfoResponse;
import com.allstarlink.dashboard.module.node.model.response.BmNodeDetailInfoResponse;
import com.allstarlink.dashboard.module.node.model.response.NodeDetailInfo;
import com.allstarlink.dashboard.module.node.service.NodeDetailInfoService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.time.Duration;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;

/**
 * 节点详细信息服务实现。
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class NodeDetailInfoServiceImpl implements NodeDetailInfoService {

    private static final DateTimeFormatter DATE_TIME_FORMATTER = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss");

    private final AllStarLinkNodeMapper allStarLinkNodeMapper;
    private final ArednNodeMapper arednNodeMapper;
    private final BrandMeisterNodeMapper brandMeisterNodeMapper;

    @Override
    public NodeDetailInfo getNodeDetailInfo(String source, String nodeId) {
        /* 1. 根据数据源选择对应的查询策略 */
        switch (source.toLowerCase()) {
            case "allstarlink":
                return getAslNodeInfo(nodeId);
            case "aredn":
                return getArednNodeInfo(nodeId);
            case "brandmeister":
                return getBmNodeInfo(nodeId);
            default:
                throw new BusinessException(BaseErrorCode.SERVICE_ERROR, "不支持的数据源: " + source);
        }
    }

    /**
     * 查询 AllStarLink 节点信息。
     *
     * @param nodeId 节点 ID
     * @return 节点详细信息
     */
    private AslNodeDetailInfoResponse getAslNodeInfo(String nodeId) {
        /* 1. 解析节点 ID */
        Integer nodeIdInt;
        try {
            nodeIdInt = Integer.parseInt(nodeId);
        } catch (NumberFormatException e) {
            throw new BusinessException(BaseErrorCode.SERVICE_ERROR, "无效的节点 ID: " + nodeId);
        }

        /* 2. 查询 DIM 表 */
        AllStarLinkNodeDO nodeDO = allStarLinkNodeMapper.selectByNodeTypeAndNodeId("allstarlink", nodeIdInt);
        if (nodeDO == null) {
            throw new BusinessException(BaseErrorCode.SERVICE_ERROR, "节点不存在: " + nodeId);
        }

        /* 3. 转换为响应对象 */
        AslNodeDetailInfoResponse response = new AslNodeDetailInfoResponse();
        response.setNodeId(String.valueOf(nodeDO.getNodeId()));
        response.setNodeType("allstarlink");
        response.setCallsign(nodeDO.getCallsign());
        response.setSiteName(nodeDO.getSiteName());
        response.setLocation(buildLocation(nodeDO.getLocationDesc(), nodeDO.getCity(), nodeDO.getCountry()));
        response.setCountry(nodeDO.getCountry());
        response.setLatitude(nodeDO.getLatitude());
        response.setLongitude(nodeDO.getLongitude());
        response.setFrequency(nodeDO.getFrequency());
        response.setTone(nodeDO.getTone());
        response.setConnections(nodeDO.getCurrentLinkCount());
        response.setLastSeen(formatDateTime(nodeDO.getLastSeen()));
        response.setUptime(formatUptime(nodeDO.getApprptuptime()));
        response.setHardware(nodeDO.getHardwareType());
        response.setAffiliation(nodeDO.getAffiliation());
        response.setTotalKeyups(nodeDO.getTotalKeyups());
        response.setTotalTxTime(formatUptime(nodeDO.getTotalTxTime()));

        return response;
    }

    /**
     * 查询 AREDN 节点信息。
     *
     * @param nodeId 节点名称
     * @return 节点详细信息
     */
    private ArednNodeDetailInfoResponse getArednNodeInfo(String nodeId) {
        /* 1. 查询 DIM 表 */
        ArednNodeDO nodeDO = arednNodeMapper.selectByName(nodeId);
        if (nodeDO == null) {
            throw new BusinessException(BaseErrorCode.SERVICE_ERROR, "节点不存在: " + nodeId);
        }

        /* 2. 转换为响应对象 */
        ArednNodeDetailInfoResponse response = new ArednNodeDetailInfoResponse();
        response.setNodeId(nodeDO.getName());
        response.setNodeType("aredn");
        response.setName(nodeDO.getName());
        response.setCallsign(nodeDO.getCallsign());
        response.setCountry(nodeDO.getCountry());
        response.setCity(nodeDO.getCity());
        response.setLatitude(nodeDO.getLatitude());
        response.setLongitude(nodeDO.getLongitude());
        response.setLastSeen(formatDateTime(nodeDO.getLastSeen()));
        response.setDeviceModel(nodeDO.getDeviceModel());
        response.setFirmwareVersion(nodeDO.getFirmwareVersion());
        response.setRfStatus(nodeDO.getRfStatus());
        response.setActiveTunnelCount(nodeDO.getActiveTunnelCount());
        response.setMeshGateway(nodeDO.getMeshGateway());
        response.setMeshSupernode(nodeDO.getMeshSupernode());
        response.setLocation(buildLocation(null, nodeDO.getCity(), nodeDO.getCountry()));

        return response;
    }

    /**
     * 查询 BrandMeister 节点信息。
     *
     * @param nodeId 节点编码（device:{type}:{id} 或 tg:{id}）
     * @return 节点详细信息
     */
    private BmNodeDetailInfoResponse getBmNodeInfo(String nodeId) {
        /* 1. 解析节点编码 */
        if (nodeId.startsWith("tg:")) {
            return getBmTalkgroupInfo(nodeId.substring(3));
        } else if (nodeId.startsWith("device:")) {
            String[] parts = nodeId.split(":");
            if (parts.length >= 3) {
                return getBmDeviceInfo(parts[2]);
            }
        }
        throw new BusinessException(BaseErrorCode.SERVICE_ERROR, "无效的 BrandMeister 节点 ID: " + nodeId);
    }

    /**
     * 查询 BrandMeister Device 信息。
     *
     * @param deviceId Device ID
     * @return 节点详细信息
     */
    private BmNodeDetailInfoResponse getBmDeviceInfo(String deviceId) {
        /* 1. 查询 DIM 表 */
        Integer deviceIdInt;
        try {
            deviceIdInt = Integer.parseInt(deviceId);
        } catch (NumberFormatException e) {
            throw new BusinessException(BaseErrorCode.SERVICE_ERROR, "无效的 Device ID: " + deviceId);
        }

        BrandMeisterNodeDO nodeDO = brandMeisterNodeMapper.selectDeviceById(deviceIdInt);
        if (nodeDO == null) {
            throw new BusinessException(BaseErrorCode.SERVICE_ERROR, "Device 不存在: " + deviceId);
        }

        /* 2. 转换为响应对象 */
        BmNodeDetailInfoResponse response = new BmNodeDetailInfoResponse();
        response.setNodeId("device:" + nodeDO.getDeviceType() + ":" + nodeDO.getDeviceId());
        response.setNodeType("brandmeister-device");
        response.setCallsign(nodeDO.getCallsign());
        response.setName(nodeDO.getName());
        response.setCountry(nodeDO.getCountry());
        response.setCity(nodeDO.getCity());
        response.setLatitude(nodeDO.getLatitude());
        response.setLongitude(nodeDO.getLongitude());
        response.setLastSeen(formatDateTime(nodeDO.getLastSeen()));
        response.setDeviceType(resolveDeviceTypeName(nodeDO.getDeviceType()));
        response.setMasterId(nodeDO.getMasterId());
        response.setHardware(nodeDO.getHardware());
        response.setFirmware(nodeDO.getFirmware());
        response.setOnline(nodeDO.getOnline());
        response.setLocation(buildLocation(null, nodeDO.getCity(), nodeDO.getCountry()));

        return response;
    }

    /**
     * 查询 BrandMeister Talkgroup 信息。
     *
     * @param tgId Talkgroup ID
     * @return 节点详细信息
     */
    private BmNodeDetailInfoResponse getBmTalkgroupInfo(String tgId) {
        /* 1. 查询 DIM 表 */
        Integer tgIdInt;
        try {
            tgIdInt = Integer.parseInt(tgId);
        } catch (NumberFormatException e) {
            throw new BusinessException(BaseErrorCode.SERVICE_ERROR, "无效的 Talkgroup ID: " + tgId);
        }

        BrandMeisterNodeDO nodeDO = brandMeisterNodeMapper.selectTalkgroupById(tgIdInt);
        if (nodeDO == null) {
            throw new BusinessException(BaseErrorCode.SERVICE_ERROR, "Talkgroup 不存在: " + tgId);
        }

        /* 2. 转换为响应对象 */
        BmNodeDetailInfoResponse response = new BmNodeDetailInfoResponse();
        response.setNodeId("tg:" + nodeDO.getTalkgroupId());
        response.setNodeType("brandmeister-talkgroup");
        response.setCallsign(String.valueOf(nodeDO.getTalkgroupId()));
        response.setName(nodeDO.getName());
        response.setTalkgroupId(nodeDO.getTalkgroupId());
        response.setDescription(nodeDO.getDescription());

        return response;
    }

    /**
     * 构建位置描述。
     *
     * @param locationDesc 位置描述
     * @param city         城市
     * @param country      国家
     * @return 完整位置描述
     */
    private String buildLocation(String locationDesc, String city, String country) {
        StringBuilder sb = new StringBuilder();
        if (locationDesc != null && !locationDesc.trim().isEmpty()) {
            sb.append(locationDesc);
        } else {
            if (city != null && !city.trim().isEmpty()) {
                sb.append(city);
            }
            if (country != null && !country.trim().isEmpty()) {
                if (sb.length() > 0) {
                    sb.append(", ");
                }
                sb.append(country);
            }
        }
        return sb.length() > 0 ? sb.toString() : null;
    }

    /**
     * 格式化日期时间。
     *
     * @param dateTime 日期时间
     * @return 格式化后的字符串
     */
    private String formatDateTime(LocalDateTime dateTime) {
        if (dateTime == null) {
            return null;
        }
        return dateTime.format(DATE_TIME_FORMATTER);
    }

    /**
     * 格式化运行时长。
     *
     * @param seconds 秒数
     * @return 格式化后的字符串（如 "72h 15m"）
     */
    private String formatUptime(Long seconds) {
        if (seconds == null || seconds <= 0) {
            return null;
        }
        long hours = seconds / 3600;
        long minutes = (seconds % 3600) / 60;
        return String.format("%dh %dm", hours, minutes);
    }

    /**
     * 解析 BrandMeister 设备类型名称。
     *
     * @param deviceType 设备类型代码
     * @return 设备类型名称
     */
    private String resolveDeviceTypeName(Integer deviceType) {
        if (deviceType == null) {
            return "Unknown";
        }
        switch (deviceType) {
            case 1: return "Repeater";
            case 2: return "Hotspot";
            case 3: return "Mobile";
            case 4: return "Gateway";
            default: return "Type " + deviceType;
        }
    }
}
