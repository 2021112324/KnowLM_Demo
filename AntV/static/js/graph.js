// 等待页面加载完成后再初始化G6
document.addEventListener('DOMContentLoaded', function() {
    // 检查G6是否已加载
    if (typeof G6 === 'undefined') {
        console.error('G6库未正确加载');
        document.getElementById('mountNode').innerHTML = `
            <div style="display: flex; align-items: center; justify-content: center; height: 100%; color: #dc3545; font-size: 18px; font-weight: 500;">
                <p>❌ G6库加载失败，请检查网络连接</p>
            </div>
        `;
        return;
    }

    // 确保容器已正确加载
    const mountNode = document.getElementById('mountNode');
    if (!mountNode) {
        console.error('无法找到图形容器 #mountNode');
        return;
    }

    // 等待一点时间确保容器已正确渲染
    setTimeout(() => {
        // 获取容器的实际尺寸
        const width = mountNode.offsetWidth || 800;
        const height = mountNode.offsetHeight || 600;

        console.log('容器尺寸:', width, height);

        // 初始化G6图实例
        const graph = new G6.TreeGraph({
            container: 'mountNode',
            width: width,
            height: height,
            modes: {
                default: [
                    {
                        type: 'drag-canvas',
                        delegate: false
                    },
                    {
                        type: 'zoom-canvas',
                        sensitivity: 0.4
                    }
                ],
            },
            defaultNode: {
                size: 36,
                anchorPoints: [[0, 0.5], [1, 0.5]],
                style: {
                    fill: '#007bff',
                    stroke: '#0056b3',
                    lineWidth: 2,
                    radius: 8
                },
                labelCfg: {
                    position: 'right',
                    offset: 15,
                    style: {
                        fontSize: 16,
                        fontWeight: 600,
                        fill: '#212529',
                        background: {
                            fill: 'rgba(255, 255, 255, 0.9)',
                            padding: [4, 8, 4, 8],
                            radius: 4
                        }
                    }
                }
            },
            defaultEdge: {
                type: 'cubic-horizontal',
                style: {
                    stroke: '#6c757d',
                    lineWidth: 2,
                    endArrow: {
                        path: G6.Arrow.triangle(5, 8, 8),
                        d: 8
                    }
                }
            },
            layout: {
                type: 'mindmap',
                direction: 'H',
                getId: function getId(d) {
                    return d.id;
                },
                getHeight: function getHeight() {
                    return 36;
                },
                getWidth: function getWidth() {
                    return 36;
                },
                getVGap: function getVGap() {
                    return 30;
                },
                getHGap: function getHGap() {
                    return 140;
                },
            }
        });

        // 存储完整数据和当前展示数据
        let fullData = {};
        let currentData = {
            id: 'Root',
            label: '根节点'
        };

        // 从后端获取图数据
        fetch('/api/graph')
            .then(response => {
                if (!response.ok) {
                    throw new Error('网络响应不正常，状态码: ' + response.status);
                }
                return response.json();
            })
            .then(data => {
                console.log('接收到的数据:', data);
                fullData = data;
                resetView();
            })
            .catch(error => {
                console.error('获取图数据失败:', error);
                // 如果从后端获取数据失败，使用默认的根节点
                fullData = {
                    id: 'Root',
                    label: '根节点'
                };
                resetView();
            });

        // 更新节点计数显示
        function updateNodeCount() {
            const allNodes = [];
            const traverse = (node) => {
                allNodes.push(node);
                if (node.children) {
                    node.children.forEach(traverse);
                }
            };
            traverse(currentData);
            document.getElementById('nodeCount').textContent = allNodes.length;
        }

        // 展开节点
        function expandNode(nodeId) {
            console.log('尝试展开节点:', nodeId);

            // 查找当前数据中的节点
            const findNodeInCurrentData = (data, id) => {
                if (data.id === id) {
                    return data;
                }
                if (data.children) {
                    for (let child of data.children) {
                        const found = findNodeInCurrentData(child, id);
                        if (found) return found;
                    }
                }
                return null;
            };

            const fullNode = findNodeInFullData(fullData, nodeId);
            const currentNode = findNodeInCurrentData(currentData, nodeId);

            console.log('完整数据中的节点:', fullNode);
            console.log('当前数据中的节点:', currentNode);

            // 如果完整数据中有子节点，但当前展示中没有，则添加
            if (fullNode && fullNode.children && fullNode.children.length > 0) {
                // 检查当前节点是否已经有子节点
                if (!currentNode.children || currentNode.children.length === 0) {
                    // 从完整数据中复制子节点结构，但不复制嵌套的子节点（只复制一层）
                    currentNode.children = fullNode.children.map(child => {
                        // 只复制基本属性，如果有子节点则标记但不复制
                        const childCopy = {
                            id: child.id,
                            label: child.label
                        };

                        // 如果子节点本身还有子节点，在currentData中也标记出来
                        if (child.children && child.children.length > 0) {
                            childCopy.children = []; // 空数组表示有子节点但未展开
                        }

                        return childCopy;
                    });

                    console.log('成功展开节点，子节点数量:', currentNode.children.length);
                    return true;
                } else {
                    console.log('节点已经展开');
                    return false;
                }
            }
            return false;
        }

        // 收起节点
        function collapseNode(nodeId) {
            console.log('尝试收起节点:', nodeId);

            // 查找当前数据中的节点
            const findAndCollapse = (data, id) => {
                if (data.id === id && data.children) {
                    // 清空子节点数组而不是删除属性
                    data.children = [];
                    return true;
                }
                if (data.children) {
                    for (let child of data.children) {
                        if (findAndCollapse(child, id)) {
                            return true;
                        }
                    }
                }
                return false;
            };

            const result = findAndCollapse(currentData, nodeId);
            console.log('收起节点结果:', result);
            return result;
        }

        // 重置视图
        function resetView() {
            console.log('重置视图，完整数据:', fullData);

            // 构建初始视图，只包含根节点和其直接子节点（不包含嵌套子节点）
            currentData = {
                id: fullData.id || 'Root',
                label: fullData.label || '根节点'
            };

            // 如果根节点有直接子节点，添加它们但不添加嵌套的子节点
            if (fullData.children && fullData.children.length > 0) {
                currentData.children = fullData.children.map(child => {
                    const childCopy = {
                        id: child.id,
                        label: child.label
                    };

                    // 如果子节点本身还有子节点，标记出来
                    if (child.children && child.children.length > 0) {
                        childCopy.children = []; // 空数组表示有子节点但未展开
                    }

                    return childCopy;
                });
            }

            console.log('当前数据:', currentData);
            graph.changeData(currentData);
            graph.fitCenter();
            updateNodeCount();
        }

        // 收起所有节点
        function collapseAll() {
            console.log('收起所有节点');

            const collapseAllNodes = (data) => {
                if (data.children) {
                    data.children = [];
                }
            };

            const traverse = (data) => {
                collapseAllNodes(data);
                if (data.children) {
                    data.children.forEach(traverse);
                }
            };

            traverse(currentData);
            graph.changeData(currentData);
            updateNodeCount();
        }

        // 显示节点详细信息
        function showNodeDetails(nodeData) {
            // 确保面板元素存在
            const panel = document.getElementById('nodeDetailPanel');
            if (!panel) {
                console.error('无法找到节点详细信息面板');
                return;
            }

            // 更新基础信息
            document.getElementById('detailId').textContent = nodeData.id || 'N/A';
            document.getElementById('detailLabel').textContent = nodeData.label || 'N/A';

            const childrenCount = nodeData.children ? nodeData.children.length : 0;
            document.getElementById('detailChildrenCount').textContent = childrenCount;

            // 清理之前的详细信息（除了基础信息项）
            const detailContent = document.querySelector('.node-detail-content');
            if (detailContent) {
                // 获取所有动态添加的 detail-item（除了基础的4个）
                const allDetailItems = Array.from(detailContent.querySelectorAll('.detail-item'));
                allDetailItems.forEach(item => {
                    // 检查是否为基础信息项
                    const valueElement = item.querySelector('.detail-value');
                    const isBaseItem = valueElement && ['detailId', 'detailLabel', 'detailChildrenCount', 'detailStatus'].includes(valueElement.id);

                    // 如果不是基础信息项，则移除
                    if (!isBaseItem) {
                        item.remove();
                    }
                });

                // 移除属性元素（如果存在）
                const existingPropertiesElement = detailContent.querySelector('.detail-properties');
                if (existingPropertiesElement) {
                    existingPropertiesElement.remove();
                }

                // 显示节点描述
                const descriptionElement = document.createElement('div');
                descriptionElement.className = 'detail-item';

                const descLabel = document.createElement('span');
                descLabel.className = 'detail-label';
                descLabel.textContent = '简介:';

                const descValue = document.createElement('span');
                descValue.className = 'detail-value';
                descValue.textContent = nodeData.description || '暂无简介';

                descriptionElement.appendChild(descLabel);
                descriptionElement.appendChild(descValue);

                // 安全地插入到 detailStatus 之前
                const statusElement = document.querySelector('#detailStatus')?.parentElement;
                if (statusElement) {
                    statusElement.parentNode.insertBefore(descriptionElement, statusElement);
                }

                // 显示节点属性
                const propertiesElementNew = document.createElement('div');
                propertiesElementNew.className = 'detail-item detail-properties';

                const propLabel = document.createElement('span');
                propLabel.className = 'detail-label';
                propLabel.textContent = '属性:';
                propertiesElementNew.appendChild(propLabel);

                const propertiesValueElement = document.createElement('div');
                propertiesValueElement.className = 'detail-value';

                if (nodeData.properties) {
                    const propertiesList = document.createElement('ul');
                    propertiesList.style.margin = '0.25rem 0 0 0';
                    propertiesList.style.paddingLeft = '1rem';

                    Object.entries(nodeData.properties).forEach(([key, value]) => {
                        const propertyItem = document.createElement('li');
                        const keyElement = document.createElement('strong');
                        keyElement.textContent = key + ': ';
                        const valueText = document.createTextNode(value);
                        propertyItem.appendChild(keyElement);
                        propertyItem.appendChild(valueText);
                        propertiesList.appendChild(propertyItem);
                    });

                    propertiesValueElement.appendChild(propertiesList);
                } else {
                    propertiesValueElement.textContent = '暂无属性';
                }

                propertiesElementNew.appendChild(propertiesValueElement);

                // 安全地插入到 descriptionElement 之后
                if (descriptionElement.parentNode) {
                    descriptionElement.parentNode.insertBefore(propertiesElementNew, descriptionElement.nextSibling);
                }

                let status = '无子节点';
                if (nodeData.children) {
                    if (nodeData.children.length > 0) {
                        status = '已展开';
                    } else {
                        // 检查在完整数据中是否有子节点
                        const fullNode = findNodeInFullData(fullData, nodeData.id);
                        if (fullNode && fullNode.children && fullNode.children.length > 0) {
                            status = '已收起';
                        }
                    }
                }
                document.getElementById('detailStatus').textContent = status;
            }

            // 显示面板
            panel.classList.add('active');

            // 确保面板可见
            console.log('显示节点详细信息面板');
        }

        // 查找完整数据中的节点（全局函数，避免重复定义）
        function findNodeInFullData(data, id) {
            if (data.id === id) {
                return data;
            }
            if (data.children) {
                for (let child of data.children) {
                    const found = findNodeInFullData(child, id);
                    if (found) return found;
                }
            }
            return null;
        }

        graph.on('node:click', (evt) => {
            const { item } = evt;
            const model = item.getModel();

            console.log('单击节点:', model.id, model);

            // 显示节点详细信息
            showNodeDetails(model);

            // 阻止事件冒泡
            evt.preventDefault();
            evt.stopPropagation();
        });

        // 添加双击事件处理函数
        graph.on('node:dblclick', (evt) => {
            const { item } = evt;
            const nodeId = item.getModel().id;
            const model = item.getModel();

            console.log('双击节点:', nodeId, model);

            // 检查节点是否有子节点（即使是空数组也表示有子节点）
            const hasChildren = model.children !== undefined;

            if (hasChildren) {
                // 如果节点有子节点，切换展开/收起状态
                if (model.children && model.children.length > 0) {
                    // 节点已展开，现在收起
                    console.log('节点已展开，现在收起');
                    collapseNode(nodeId);
                    graph.refreshLayout();
                } else {
                    // 节点已收起，现在展开
                    console.log('节点已收起，现在展开');
                    if (expandNode(nodeId)) {
                        graph.refreshLayout();
                    }
                }
            } else {
                // 节点没有任何子节点信息
                console.log('节点没有任何子节点');
            }

            updateNodeCount();
        });

        // 绑定按钮事件
        document.getElementById('resetBtn').addEventListener('click', resetView, { passive: true });
        document.getElementById('collapseAllBtn').addEventListener('click', collapseAll, { passive: true });

        // 绑定详细信息面板关闭事件
        document.getElementById('closeDetailPanel').addEventListener('click', function() {
            document.getElementById('nodeDetailPanel').classList.remove('active');
        });

        // 点击面板外区域关闭面板
        document.addEventListener('click', function(event) {
            const panel = document.getElementById('nodeDetailPanel');
            if (!panel) return;

            const isClickInsidePanel = panel.contains(event.target);
            const isClickOnNode = event.target.closest && event.target.closest('.g6-node');

            // 如果点击不在面板内且不是点击节点，则关闭面板
            if (panel.classList.contains('active') && !isClickInsidePanel && !isClickOnNode) {
                panel.classList.remove('active');
            }
        });

        // 添加画布点击事件，点击画布空白处关闭面板
        graph.on('canvas:click', () => {
            const panel = document.getElementById('nodeDetailPanel');
            if (panel && panel.classList.contains('active')) {
                panel.classList.remove('active');
            }
        });

        // 初始渲染
        console.log('初始渲染');
        graph.data(currentData);
        graph.render();
        graph.fitCenter();
        updateNodeCount();

        // 窗口大小变化时重绘
        window.addEventListener('resize', () => {
            if (graph) {
                const mountNode = document.getElementById('mountNode');
                graph.changeSize(
                    mountNode.offsetWidth,
                    mountNode.offsetHeight
                );
            }
        }, { passive: true });
    }, 100); // 等待100毫秒确保DOM完全加载
});
