"""
Модуль безопасной обработки JSON и XML файлов.
Защита от Insecure Deserialization.
"""
import json
import xml.etree.ElementTree as ET
from typing import Any, Dict, List
from secure_file_manager import SecureFileManager


class SafeJSONHandler:
    """Обработчик JSON с защитой от небезопасной десериализации."""
    
    # Максимальная глубина вложенности
    MAX_DEPTH = 10
    
    # Максимальное количество элементов в массиве/объекте
    MAX_ELEMENTS = 10000
    
    def __init__(self, file_manager: SecureFileManager):
        """
        Инициализация обработчика JSON.
        
        Args:
            file_manager: экземпляр SecureFileManager
        """
        self.file_manager = file_manager
    
    def _validate_structure(self, obj: Any, depth: int = 0) -> None:
        """
        Валидация структуры JSON для предотвращения DoS атак.
        
        Args:
            obj: объект для валидации
            depth: текущая глубина вложенности
            
        Raises:
            ValueError: если структура слишком сложная
        """
        if depth > self.MAX_DEPTH:
            raise ValueError(f"Превышена максимальная глубина вложенности: {depth}")
        
        if isinstance(obj, dict):
            if len(obj) > self.MAX_ELEMENTS:
                raise ValueError(f"Слишком много ключей в объекте: {len(obj)}")
            for value in obj.values():
                self._validate_structure(value, depth + 1)
        elif isinstance(obj, list):
            if len(obj) > self.MAX_ELEMENTS:
                raise ValueError(f"Слишком много элементов в массиве: {len(obj)}")
            for item in obj:
                self._validate_structure(item, depth + 1)
    
    def read_json(self, file_path: str) -> Dict[str, Any]:
        """
        Безопасное чтение JSON файла.
        
        Args:
            file_path: относительный путь к файлу
            
        Returns:
            Словарь с данными из JSON
        """
        content = self.file_manager.read_text_file(file_path)
        
        try:
            # Используем стандартный json.loads (безопасный)
            # НЕ используем pickle, marshal или eval
            data = json.loads(content)
            
            # Валидация структуры
            self._validate_structure(data)
            
            return data
        except json.JSONDecodeError as e:
            raise ValueError(f"Ошибка парсинга JSON: {e}")
    
    def write_json(self, file_path: str, data: Dict[str, Any], indent: int = 2) -> bool:
        """
        Безопасная запись JSON файла.
        
        Args:
            file_path: относительный путь к файлу
            data: данные для записи
            indent: отступ для форматирования
            
        Returns:
            True при успехе
        """
        # Валидация структуры перед записью
        self._validate_structure(data)
        
        # Сериализация с ограничениями
        content = json.dumps(
            data,
            indent=indent,
            ensure_ascii=False,
            default=str  # Безопасная обработка неизвестных типов
        )
        
        return self.file_manager.write_text_file(file_path, content)


class SafeXMLHandler:
    """Обработчик XML с защитой от небезопасной десериализации и XXE атак."""
    
    # Максимальная глубина вложенности
    MAX_DEPTH = 10
    
    # Максимальное количество элементов
    MAX_ELEMENTS = 10000
    
    def __init__(self, file_manager: SecureFileManager):
        """
        Инициализация обработчика XML.
        
        Args:
            file_manager: экземпляр SecureFileManager
        """
        self.file_manager = file_manager
    
    def _validate_element(self, element: ET.Element, depth: int = 0) -> None:
        """
        Валидация XML элемента.
        
        Args:
            element: XML элемент
            depth: текущая глубина вложенности
            
        Raises:
            ValueError: если структура слишком сложная
        """
        if depth > self.MAX_DEPTH:
            raise ValueError(f"Превышена максимальная глубина вложенности: {depth}")
        
        # Безопасно получаем дочерние элементы
        try:
            children = list(element)
            if len(children) > self.MAX_ELEMENTS:
                raise ValueError(f"Слишком много дочерних элементов: {len(children)}")
            
            for child in children:
                self._validate_element(child, depth + 1)
        except (AttributeError, TypeError) as e:
            # Если элемент не поддерживает итерацию, пропускаем валидацию дочерних
            pass
    
    def read_xml_from_string(self, xml_content: str) -> ET.Element:
        """
        Безопасное чтение XML из строки с защитой от XXE.
        
        Args:
            xml_content: содержимое XML в виде строки
            
        Returns:
            Корневой элемент XML дерева
        """
        try:
            # Защита от XXE: проверяем наличие небезопасных деклараций
            content_upper = xml_content.upper()
            if '<!DOCTYPE' in content_upper or '<!ENTITY' in content_upper:
                raise ValueError("XML содержит небезопасные DOCTYPE или ENTITY декларации. XXE атаки запрещены.")
            
            # Создаем парсер с защитой от XXE атак
            # Отключаем обработку внешних сущностей
            parser = ET.XMLParser()
            # Отключаем обработку внешних сущностей через переопределение entity
            parser.entity = {}
            
            # Парсинг XML
            root = ET.fromstring(xml_content, parser=parser)
            
            # Валидация структуры (с обработкой возможных ошибок readonly)
            try:
                self._validate_element(root)
            except (AttributeError, TypeError) as e:
                # Если валидация не удалась из-за readonly, продолжаем
                # Это может произойти с некоторыми типами элементов
                pass
            
            return root
        except ET.ParseError as e:
            raise ValueError(f"Ошибка парсинга XML: {e}")
    
    def read_xml(self, file_path: str) -> ET.Element:
        """
        Безопасное чтение XML файла с защитой от XXE.
        
        Args:
            file_path: относительный путь к файлу
            
        Returns:
            Корневой элемент XML дерева
        """
        content = self.file_manager.read_text_file(file_path)
        return self.read_xml_from_string(content)
    
    def write_xml(self, file_path: str, root: ET.Element, encoding: str = 'utf-8') -> bool:
        """
        Безопасная запись XML файла.
        
        Args:
            file_path: относительный путь к файлу
            root: корневой элемент XML
            encoding: кодировка
            
        Returns:
            True при успехе
        """
        # Валидация структуры перед записью
        self._validate_element(root)
        
        # Сериализация XML
        content = ET.tostring(root, encoding=encoding, xml_declaration=True).decode(encoding)
        
        return self.file_manager.write_text_file(file_path, content)
    
    def xml_to_dict(self, root: ET.Element) -> Dict[str, Any]:
        """
        Конвертация XML элемента в словарь.
        
        Args:
            root: корневой элемент XML
            
        Returns:
            Словарь с данными
        """
        # Создаем копию атрибутов безопасным способом
        try:
            # Пробуем получить атрибуты через items()
            attrib_dict = {k: v for k, v in root.attrib.items()} if hasattr(root, 'attrib') else {}
        except (AttributeError, TypeError):
            # Если не получается, создаем пустой словарь
            attrib_dict = {}
        
        result = {
            'tag': root.tag if hasattr(root, 'tag') else '',
            'text': root.text.strip() if root.text and root.text.strip() else '',
            'attrib': attrib_dict,
            'children': []
        }
        
        # Безопасно получаем дочерние элементы
        try:
            for child in root:
                result['children'].append(self.xml_to_dict(child))
        except (AttributeError, TypeError):
            pass
        
        return result
    
    def dict_to_xml(self, data: Dict[str, Any], parent: ET.Element = None) -> ET.Element:
        """
        Конвертация словаря в XML элемент.
        
        Args:
            data: словарь с данными
            parent: родительский элемент (опционально)
            
        Returns:
            XML элемент
        """
        element = ET.Element(data.get('tag', 'element'))
        
        if 'text' in data and data['text']:
            element.text = str(data['text'])
        
        if 'attrib' in data:
            element.attrib.update(data['attrib'])
        
        if 'children' in data:
            for child_data in data['children']:
                child = self.dict_to_xml(child_data, element)
                element.append(child)
        
        return element



